-- CineMax 4.0: catálogo independente dos outros projetos.
-- Aplicar somente no projeto escolhido para CineMax.
-- Nenhum token TeraBox ou URL temporário deve ser gravado em campos públicos.
begin;
create table public.cinemax_catalogo (
 id bigint generated always as identity (start with 1000) primary key,
 titulo text not null check (char_length(titulo) between 1 and 150),
 ano integer check (ano between 1880 and 2100),
 genero text not null default '',
 sinopse text not null default '',
 idioma text not null default 'Português',
 capa_url text check (capa_url is null or capa_url ~ '^https://'),
 origem text not null default 'terabox' check (origem in ('terabox','direto')),
 arquivo_ref text not null check (char_length(arquivo_ref) between 1 and 2048),
 qualidade integer check (qualidade in (480,720,1080)),
 autorizado boolean not null default false,
 validado boolean not null default false,
 publicado boolean not null default false,
 criado_em timestamptz not null default now(),
 atualizado_em timestamptz not null default now(),
 check (not publicado or (autorizado and validado))
);
alter table public.cinemax_catalogo enable row level security;
revoke all on public.cinemax_catalogo from public, anon, authenticated;
grant select, insert, update, delete on public.cinemax_catalogo to service_role;
grant usage, select on sequence public.cinemax_catalogo_id_seq to service_role;
-- A futura função de catálogo deverá retornar somente metadados aprovados;
-- o identificador do arquivo e credenciais ficam no backend.
-- Sem grants a clientes, sem políticas públicas e sem dados fictícios.
commit;
