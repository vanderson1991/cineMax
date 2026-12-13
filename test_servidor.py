import io
import json
import os
import subprocess
import tempfile
from pathlib import Path
from aiohttp import FormData
from aiohttp.test_utils import AioHTTPTestCase
from PIL import Image

temp = tempfile.TemporaryDirectory()
os.environ["CINE_DATA"] = temp.name
os.environ["CINE_ADMIN_PASSWORD"] = "senha-local-de-teste-123"
os.environ["CINE_INSECURE_LOCAL"] = "1"
import servidor

class BibliotecaTest(AioHTTPTestCase):
    async def get_application(self):
        return servidor.make_app()

    async def test_upload_publicacao_range_exclusao(self):
        headers = {"X-Cine-Admin":"1"}
        r = await self.client.get("/api/admin/filmes")
        self.assertEqual(r.status,401)
        r = await self.client.post("/api/admin/login",json={"password":"errada"},headers=headers)
        self.assertEqual(r.status,401)
        r = await self.client.post("/api/admin/login",json={"password":os.environ["CINE_ADMIN_PASSWORD"]},headers=headers)
        self.assertEqual(r.status,200)
        previous = await (await self.client.get("/api/revision")).json()
        path = Path(temp.name)/"teste.mp4"
        subprocess.run(["ffmpeg","-y","-f","lavfi","-i","color=c=blue:s=320x180:d=1","-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",str(path)],check=True,capture_output=True)
        image = io.BytesIO()
        Image.new("RGB",(320,480),"blue").save(image,"JPEG")
        data = FormData()
        for k,v in {"titulo":"Vídeo de teste","ano":"2026","genero":"Ação","idioma":"Português","sinopse":"Vídeo sintético","direitos":"sim"}.items():
            data.add_field(k,v)
        data.add_field("video",path.read_bytes(),filename="teste.mp4",content_type="video/mp4")
        data.add_field("capa",image.getvalue(),filename="capa.jpg",content_type="image/jpeg")
        r = await self.client.post("/api/admin/filmes",data=data,headers=headers)
        self.assertEqual(r.status,201,await r.text())
        ident = (await r.json())["id"]
        self.assertGreaterEqual(ident,1000)
        r = await self.client.get("/biblioteca.js")
        library = json.loads((await r.text()).split("window.CINE_BIBLIOTECA=")[1].split(";\n")[0])
        item = next(i for i in library if i["id"]==ident)
        self.assertEqual(item["t"],"Vídeo de teste")
        self.assertTrue(item["ownUpload"])
        now = await (await self.client.get("/api/revision")).json()
        self.assertNotEqual(previous,now)
        r = await self.client.get("/"+item["url"],headers={"Range":"bytes=0-31"})
        self.assertEqual(r.status,206)
        self.assertEqual(await r.read(),path.read_bytes()[:32])
        r = await self.client.get("/"+item["img"])
        self.assertEqual(r.status,200)
        await r.read()
        r = await self.client.delete("/api/admin/filmes/"+str(ident))
        self.assertEqual(r.status,403)
        r = await self.client.delete("/api/admin/filmes/"+str(ident),headers=headers)
        self.assertEqual(r.status,200)
        r = await self.client.get("/"+item["url"])
        self.assertEqual(r.status,404)

    async def test_frontend(self):
        for path in ("/","/admin.html","/catalogo.js","/version.json","/biblioteca.js"):
            r = await self.client.get(path)
            self.assertEqual(r.status,200,path)
            await r.read()
        r = await self.client.get("/servidor.py")
        self.assertEqual(r.status,404)

    async def test_mkv_dual_audio(self):
        headers = {"X-Cine-Admin":"1"}
        r = await self.client.post("/api/admin/login",json={"password":os.environ["CINE_ADMIN_PASSWORD"]},headers=headers)
        self.assertEqual(r.status,200)
        path=Path(temp.name)/"dual.mkv"
        subprocess.run(["ffmpeg","-y","-f","lavfi","-i","color=c=red:s=320x180:d=1","-f","lavfi","-i","sine=frequency=440:duration=1","-f","lavfi","-i","sine=frequency=880:duration=1","-map","0:v","-map","1:a","-map","2:a","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-metadata:s:a:0","language=eng","-metadata:s:a:1","language=por",str(path)],check=True,capture_output=True)
        cover=io.BytesIO()
        Image.new("RGB",(320,480),"red").save(cover,"JPEG")
        def form(audio):
            data=FormData()
            for k,v in {"titulo":"Dual teste","ano":"2026","genero":"Ação","idioma":"Português","sinopse":"","direitos":"sim","audio":audio}.items():
                data.add_field(k,v)
            data.add_field("video",path.read_bytes(),filename="dual.mkv",content_type="video/x-matroska")
            data.add_field("capa",cover.getvalue(),filename="capa.jpg",content_type="image/jpeg")
            return data
        r=await self.client.post("/api/admin/filmes",headers=headers,data=form("por"))
        self.assertEqual(r.status,201,await r.text())
        ident=(await r.json())["id"]
        rows=await (await self.client.get("/api/admin/filmes")).json()
        movie=next(x for x in rows if x["id"]==ident)
        out=Path(temp.name)/"media"/movie["chave"]/"filme.mp4"
        probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(out)]))
        audio=[x for x in probe["streams"] if x["codec_type"]=="audio"]
        self.assertEqual(len(audio),1)
        self.assertEqual(audio[0]["tags"]["language"],"por")
        self.assertEqual(next(x for x in probe["streams"] if x["codec_type"]=="video")["codec_name"],"h264")
        r=await self.client.get("/media/"+movie["chave"]+"/filme.mp4",headers={"Range":"bytes=0-31"})
        self.assertEqual(r.status,206)
        await r.read()
        r=await self.client.delete("/api/admin/filmes/"+str(ident),headers=headers)
        self.assertEqual(r.status,200)

    async def test_direct_url(self):
        headers={"X-Cine-Admin":"1"}
        r=await self.client.post("/api/admin/login",json={"password":os.environ["CINE_ADMIN_PASSWORD"]},headers=headers)
        self.assertEqual(r.status,200)
        cover=io.BytesIO()
        Image.new("RGB",(320,480),"green").save(cover,"JPEG")
        def form(url):
            data=FormData()
            for k,v in {"titulo":"Link teste","ano":"2026","genero":"Ação","idioma":"Português","sinopse":"","direitos":"sim","video_url":url}.items():
                data.add_field(k,v)
            data.add_field("capa",cover.getvalue(),filename="capa.jpg",content_type="image/jpeg")
            return data
        r=await self.client.post("/api/admin/filmes",headers=headers,data=form("https://example.org/s/share"))
        self.assertEqual(r.status,400)
        r=await self.client.post("/api/admin/filmes",headers=headers,data=form("https://example.org/video.mp4"))
        self.assertEqual(r.status,201,await r.text())
        ident=(await r.json())["id"]
        lib=await (await self.client.get("/biblioteca.js")).text()
        self.assertIn("https://example.org/video.mp4",lib)
        r=await self.client.delete("/api/admin/filmes/"+str(ident),headers=headers)
        self.assertEqual(r.status,200)
