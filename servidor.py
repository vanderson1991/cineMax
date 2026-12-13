"""CineMax 4: servidor de biblioteca própria. Execute atrás de HTTPS."""
import asyncio
import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import sqlite3
import time
import uuid
from pathlib import Path
from urllib.parse import urlsplit

from aiohttp import web
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("CINE_DATA", str(ROOT.parent / "cinemax-data"))).resolve()
MAX_VIDEO = int(os.environ.get("CINE_MAX_VIDEO_MB", "4096")) * 1024 * 1024
MAX_COVER = 10 * 1024 * 1024
LOCAL = os.environ.get("CINE_INSECURE_LOCAL") == "1"
PASSWORD = os.environ.get("CINE_ADMIN_PASSWORD", "")
SECRET = secrets.token_bytes(32)
COOKIE = "cine_admin"
ID_RE = re.compile(r"[a-f0-9]{32}")
Image.MAX_IMAGE_PIXELS = 20_000_000
LOGIN_FAILURES = {}
UPLOAD_LOCK = asyncio.Lock()

def db():
    con = sqlite3.connect(DATA / "catalogo.sqlite3")
    con.row_factory = sqlite3.Row
    return con

def init():
    if len(PASSWORD) < 12:
        raise RuntimeError("Defina CINE_ADMIN_PASSWORD com 12 ou mais caracteres.")
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "media").mkdir(exist_ok=True)
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS filmes(
            id INTEGER PRIMARY KEY AUTOINCREMENT, chave TEXT UNIQUE NOT NULL,
            titulo TEXT NOT NULL, ano INTEGER NOT NULL, genero TEXT NOT NULL,
            sinopse TEXT NOT NULL, idioma TEXT NOT NULL, bytes INTEGER NOT NULL,
            criado INTEGER NOT NULL)""")
        con.execute("INSERT OR IGNORE INTO sqlite_sequence(name,seq) SELECT 'filmes',999 WHERE NOT EXISTS(SELECT 1 FROM sqlite_sequence WHERE name='filmes')")
        if "video_url" not in {r[1] for r in con.execute("PRAGMA table_info(filmes)")}:
            con.execute("ALTER TABLE filmes ADD COLUMN video_url TEXT NOT NULL DEFAULT ''")
        con.execute("CREATE TABLE IF NOT EXISTS estado(id INTEGER PRIMARY KEY, rev TEXT NOT NULL)")
        con.execute("INSERT OR IGNORE INTO estado VALUES(1,'inicial')")

def revision(con):
    return con.execute("SELECT rev FROM estado WHERE id=1").fetchone()[0]

def touch(con):
    con.execute("UPDATE estado SET rev=? WHERE id=1", (uuid.uuid4().hex,))

def sign(payload):
    return hmac.new(SECRET, payload.encode(), hashlib.sha256).hexdigest()

def authorized(request):
    raw = request.cookies.get(COOKIE, "")
    try:
        stamp, nonce, mac = raw.split(".")
        return int(stamp) > time.time() and hmac.compare_digest(mac, sign(stamp+"."+nonce))
    except (ValueError, TypeError):
        return False

def admin(request, mutate=False):
    if not authorized(request):
        raise web.HTTPUnauthorized(text="Entre no painel.")
    if mutate and request.headers.get("X-Cine-Admin") != "1":
        raise web.HTTPForbidden(text="Requisição inválida.")

def nocache(response):
    response.headers["Cache-Control"] = "no-store"
    return response

async def login(request):
    if request.headers.get("X-Cine-Admin") != "1" or request.content_type != "application/json":
        raise web.HTTPForbidden()
    ip = request.remote or "unknown"
    now = time.monotonic()
    for key, value in list(LOGIN_FAILURES.items()):
        if now - value[1] > 300:
            LOGIN_FAILURES.pop(key, None)
    count, since = LOGIN_FAILURES.get(ip, (0, now))
    if count >= 8:
        raise web.HTTPTooManyRequests(text="Muitas tentativas. Tente em cinco minutos.")
    try:
        body = bytearray()
        async for chunk in request.content.iter_chunked(4096):
            body.extend(chunk)
            if len(body) > 4096:
                raise ValueError()
        supplied = json.loads(body).get("password", "")
        if not isinstance(supplied, str):
            raise ValueError()
    except (ValueError, TypeError, AttributeError):
        raise web.HTTPBadRequest(text="Dados inválidos.")
    if not hmac.compare_digest(supplied.encode(), PASSWORD.encode()):
        LOGIN_FAILURES[ip] = (count+1, since)
        raise web.HTTPUnauthorized(text="Senha incorreta.")
    LOGIN_FAILURES.pop(ip, None)
    payload = str(int(time.time())+43200)+"."+secrets.token_hex(16)
    res = nocache(web.json_response({"ok": True}))
    res.set_cookie(COOKIE, payload+"."+sign(payload), max_age=43200, httponly=True,
                   secure=not LOCAL, samesite="Strict", path="/")
    return res

async def logout(request):
    admin(request, True)
    res = nocache(web.json_response({"ok": True}))
    res.del_cookie(COOKIE, path="/")
    return res

def listing():
    with db() as con:
        rows = [dict(r) for r in con.execute("SELECT * FROM filmes ORDER BY id DESC")]
        rev = revision(con)
    return rows, rev

async def list_admin(request):
    admin(request)
    rows, _ = listing()
    return nocache(web.json_response(rows))

async def get_revision(request):
    with db() as con:
        rev = revision(con)
    return nocache(web.json_response({"revision": rev}))

async def library(request):
    rows, rev = listing()
    items = []
    for r in rows:
        prefix = "media/"+r["chave"]+"/"
        items.append(dict(id=r["id"], t=r["titulo"], cat="Filmes", year=r["ano"],
            img=prefix+"capa.jpg", url=r["video_url"] or prefix+"filme.mp4",
            meta=r["genero"]+" · Longa · "+r["idioma"]+" · "+str(r["ano"]),
            desc=r["sinopse"], credit="Biblioteca CineMax · publicação autorizada pelo administrador.",
            liveAction=True, freeVerified=True, external=False, ownUpload=True))
    return nocache(web.Response(text="window.CINE_BIBLIOTECA="+json.dumps(items,ensure_ascii=True)+";\nwindow.CINE_BIBLIOTECA_REV="+json.dumps(rev)+";\n",content_type="application/javascript"))

async def save_part(part, dest, maximum):
    size = 0
    with dest.open("wb") as out:
        while True:
            chunk = await part.read_chunk(65536)
            if not chunk:
                break
            size += len(chunk)
            if size > maximum:
                raise web.HTTPRequestEntityTooLarge(max_size=maximum,actual_size=size)
            await asyncio.to_thread(out.write,chunk)
    return size

def convert_cover(source, target):
    with Image.open(source) as img:
        if img.format not in ("JPEG","PNG","WEBP") or img.width*img.height > 20_000_000:
            raise ValueError("Capa inválida.")
        img = ImageOps.exif_transpose(img)
        img.thumbnail((800,1200))
        img.convert("RGB").save(target,"JPEG",quality=88)

async def run_media_tool(*args):
    if not shutil.which(args[0]):
        raise web.HTTPServiceUnavailable(text="FFmpeg não instalado no servidor. Instale ffmpeg para preparar MKV ou escolher áudio.")
    proc = await asyncio.create_subprocess_exec(*args, stdout=asyncio.subprocess.PIPE,
                                               stderr=asyncio.subprocess.DEVNULL)
    try:
        out, _ = await asyncio.wait_for(proc.communicate(), timeout=7200)
    except (asyncio.TimeoutError, asyncio.CancelledError):
        if proc.returncode is None:
            proc.kill()
            await proc.wait()
        raise
    if proc.returncode:
        raise web.HTTPBadRequest(text="Não foi possível preparar o vídeo. Verifique o arquivo e o espaço disponível.")
    return out

async def prepare_video(stage, kind, audio_choice):
    source = stage / "entrada"
    target = stage / "filme.mp4"
    if kind == "mp4" and audio_choice == "original":
        source.rename(target)
        return target.stat().st_size
    try:
        raw = await run_media_tool("ffprobe","-v","error","-show_streams","-of","json",str(source))
        streams = json.loads(raw)["streams"]
    except (ValueError, KeyError):
        raise web.HTTPBadRequest(text="Não foi possível identificar as faixas do arquivo.")
    video = next((x for x in streams if x.get("codec_type")=="video" and not x.get("disposition",{}).get("attached_pic")),None)
    if not video or video.get("codec_name")!="h264" or video.get("pix_fmt") not in ("yuv420p","yuvj420p"):
        raise web.HTTPBadRequest(text="Para esta etapa, envie vídeo H.264/x264 de 8 bits (yuv420p).")
    tracks = [x for x in streams if x.get("codec_type")=="audio"]
    selected = None
    if audio_choice in ("first","second"):
        i = 0 if audio_choice=="first" else 1
        if len(tracks)<=i:
            raise web.HTTPBadRequest(text="A faixa de áudio selecionada não existe neste arquivo.")
        selected=tracks[i]
    elif audio_choice in ("por","eng"):
        langs = {"por":{"por","pt","pt-br","pt-pt","pob"},"eng":{"eng","en","en-us","en-gb"}}
        selected=next((x for x in tracks if str(x.get("tags",{}).get("language","")).lower() in langs[audio_choice]),None)
        if selected is None:
            raise web.HTTPBadRequest(text="Idioma não identificado no arquivo. Selecione faixa 1 ou faixa 2.")
    elif tracks:
        selected=next((x for x in tracks if x.get("disposition",{}).get("default")),tracks[0])
    args=["ffmpeg","-nostdin","-v","error","-y","-i",str(source),"-map","0:"+str(video["index"]),"-c:v","copy"]
    if selected is not None:
        args += ["-map","0:"+str(selected["index"])]
        if selected.get("codec_name")=="aac" and selected.get("channels",0)<=2:
            args += ["-c:a","copy"]
        else:
            args += ["-c:a","aac","-ac","2","-b:a","192k"]
    else:
        args += ["-an"]
    args += ["-sn","-dn","-movflags","+faststart","-f","mp4",str(target)]
    try:
        await run_media_tool(*args)
    except asyncio.TimeoutError:
        raise web.HTTPRequestTimeout(text="Tempo de preparação excedido.")
    size=target.stat().st_size
    if not size or size>MAX_VIDEO:
        raise web.HTTPBadRequest(text="Vídeo final excede o limite permitido ou está vazio.")
    source.unlink()
    return size

def valid_direct_url(value):
    if not value or len(value)>2048 or re.search(r"[\s<>\"'\\]", value):
        return False
    try:
        u=urlsplit(value)
        return bool(u.scheme=="https" and u.hostname and not u.username and not u.password
                    and u.port in (None,443) and not u.fragment
                    and u.path.lower().endswith((".mp4",".webm",".m4v")))
    except ValueError:
        return False

async def upload(request):
    admin(request, True)
    if UPLOAD_LOCK.locked():
        raise web.HTTPConflict(text="Já existe um envio em andamento.")
    async with UPLOAD_LOCK:
        key = uuid.uuid4().hex
        stage = DATA / ("upload-"+key)
        final = DATA / "media" / key
        stage.mkdir()
        published = False
        try:
            reader = await request.multipart()
            fields = {}
            size = 0
            kind = None
            seen = set()
            while True:
                part = await reader.next()
                if part is None:
                    break
                name = part.name
                if name in seen or name not in {"video","capa","titulo","ano","genero","sinopse","idioma","direitos","audio","video_url"}:
                    raise web.HTTPBadRequest(text="Campo inválido.")
                seen.add(name)
                if name == "video":
                    size = await save_part(part,stage/"entrada",MAX_VIDEO)
                    with (stage/"entrada").open("rb") as f:
                        header = f.read(12)
                    if size >= 24 and header[4:8] == b"ftyp":
                        kind = "mp4"
                    elif size >= 24 and header[:4] == b"\x1a\x45\xdf\xa3":
                        kind = "mkv"
                    else:
                        raise web.HTTPBadRequest(text="Envie um arquivo MP4 ou MKV válido.")
                elif name == "capa":
                    await save_part(part,stage/"original",MAX_COVER)
                    try:
                        await asyncio.to_thread(convert_cover,stage/"original",stage/"capa.jpg")
                    except (OSError,ValueError,Image.DecompressionBombError):
                        raise web.HTTPBadRequest(text="Capa inválida.")
                    (stage/"original").unlink()
                else:
                    value = bytearray()
                    while True:
                        chunk = await part.read_chunk(8192)
                        if not chunk:
                            break
                        value.extend(chunk)
                        if len(value)>16000:
                            raise web.HTTPBadRequest(text="Texto muito longo.")
                    fields[name] = value.decode("utf-8").strip()
            title, genre, desc, lang = (fields.get(k,"") for k in ("titulo","genero","sinopse","idioma"))
            try:
                year = int(fields.get("ano",""))
            except ValueError:
                year = 0
            if not (1<=len(title)<=150 and 1<=len(genre)<=80 and len(desc)<=3000 and 1<=len(lang)<=60 and 1880<=year<=2100):
                raise web.HTTPBadRequest(text="Confira título, ano, gênero, idioma e sinopse.")
            if fields.get("direitos")!="sim":
                raise web.HTTPBadRequest(text="Confirme a autorização para publicar.")
            direct_url = fields.get("video_url","")
            if not (stage/"capa.jpg").is_file() or (not size and not direct_url):
                raise web.HTTPBadRequest(text="Selecione vídeo ou link direto e capa.")
            if direct_url and (size or not valid_direct_url(direct_url)):
                raise web.HTTPBadRequest(text="Use apenas um link HTTPS direto MP4, M4V ou WebM, sem arquivo simultâneo. Link de compartilhamento não é vídeo direto.")
            audio_choice = fields.get("audio","original")
            if audio_choice not in ("original","first","second","por","eng"):
                raise web.HTTPBadRequest(text="Opção de áudio inválida.")
            if not direct_url:
                size = await prepare_video(stage,kind,audio_choice)
                if audio_choice=="por":
                    lang="Português"
                elif audio_choice=="eng":
                    lang="Inglês"
            elif audio_choice!="original":
                raise web.HTTPBadRequest(text="A escolha de áudio exige upload do arquivo.")
            stage.rename(final)
            with db() as con:
                cur = con.execute("INSERT INTO filmes(chave,titulo,ano,genero,sinopse,idioma,bytes,criado,video_url) VALUES(?,?,?,?,?,?,?,?,?)",(key,title,year,genre,desc,lang,size,int(time.time()),direct_url))
                if cur.lastrowid >= 100000:
                    raise web.HTTPConflict(text="Limite da biblioteca atingido.")
                touch(con)
            published = True
            return nocache(web.json_response({"ok":True,"id":cur.lastrowid},status=201))
        except (ValueError, UnicodeError):
            raise web.HTTPBadRequest(text="Envio inválido.")
        finally:
            if not published:
                shutil.rmtree(stage,ignore_errors=True)
                shutil.rmtree(final,ignore_errors=True)

async def delete(request):
    admin(request, True)
    ident = int(request.match_info["id"])
    with db() as con:
        row = con.execute("SELECT chave FROM filmes WHERE id=?",(ident,)).fetchone()
        if row is None:
            raise web.HTTPNotFound()
        con.execute("DELETE FROM filmes WHERE id=?",(ident,))
        touch(con)
    shutil.rmtree(DATA/"media"/row["chave"],ignore_errors=True)
    return nocache(web.json_response({"ok":True}))

async def media(request):
    key, name = request.match_info["key"],request.match_info["name"]
    if not ID_RE.fullmatch(key) or name not in ("filme.mp4","capa.jpg"):
        raise web.HTTPNotFound()
    with db() as con:
        if not con.execute("SELECT 1 FROM filmes WHERE chave=?",(key,)).fetchone():
            raise web.HTTPNotFound()
    path = DATA/"media"/key/name
    if not path.is_file():
        raise web.HTTPNotFound()
    return web.FileResponse(path,headers={"Cache-Control":"private, max-age=300","X-Content-Type-Options":"nosniff"})

async def root_file(request):
    name = request.match_info.get("name","index.html")
    if name not in ("index.html","catalogo.js","version.json","admin.html"):
        raise web.HTTPNotFound()
    return nocache(web.FileResponse(ROOT/name))

async def asset(request):
    directory,name=request.match_info["directory"],request.match_info["name"]
    if directory not in ("capas","avatars") or not re.fullmatch(r"[A-Za-z0-9_.-]+\.(?:jpg|jpeg|png|webp|svg|gif)",name,re.I):
        raise web.HTTPNotFound()
    path=ROOT/directory/name
    if not path.is_file():
        raise web.HTTPNotFound()
    return web.FileResponse(path)

def make_app():
    init()
    app = web.Application(client_max_size=MAX_VIDEO+MAX_COVER+1024*1024)
    app.router.add_get("/",root_file)
    app.router.add_get("/{name:index\\.html|catalogo\\.js|version\\.json|admin\\.html}",root_file)
    app.router.add_get("/admin",lambda request:web.HTTPFound("/admin.html"))
    app.router.add_get("/biblioteca.js",library)
    app.router.add_get("/api/revision",get_revision)
    app.router.add_get("/api/admin/filmes",list_admin)
    app.router.add_post("/api/admin/login",login)
    app.router.add_post("/api/admin/logout",logout)
    app.router.add_post("/api/admin/filmes",upload)
    app.router.add_delete("/api/admin/filmes/{id:\\d+}",delete)
    app.router.add_get("/media/{key}/{name}",media)
    app.router.add_get("/{directory:capas|avatars}/{name}",asset)
    return app

if __name__=="__main__":
    web.run_app(make_app(),host=os.environ.get("CINE_HOST","127.0.0.1"),port=int(os.environ.get("PORT","8080")))
