-- =====================================================================
-- Plataforma LYSI · 002 · Funciones de permisos fuera de la API
-- Corrige las advertencias del control de seguridad de Supabase:
-- las funciones de permisos y los triggers pasan al esquema "privado",
-- que la API no publica, y nadie las puede llamar como /rpc.
-- Las políticas siguen funcionando igual (apuntan a la función, no al nombre).
-- =====================================================================

create schema if not exists privado;
revoke all on schema privado from public;
grant usage on schema privado to authenticated;

alter function public.nivel_num(text)            set schema privado;
alter function public.es_admin()                 set schema privado;
alter function public.mi_legajo()                set schema privado;
alter function public.puede(text, text, text)    set schema privado;
alter function public.es_de_oficina()            set schema privado;
alter function public.anotar()                   set schema privado;
alter function public.nueva_cuenta()             set schema privado;

-- Ruta de búsqueda fija en todas
alter function privado.nivel_num(text)         set search_path = '';
alter function privado.es_admin()              set search_path = public, privado;
alter function privado.mi_legajo()             set search_path = public, privado;
alter function privado.puede(text, text, text) set search_path = public, privado;
alter function privado.es_de_oficina()         set search_path = public, privado;
alter function privado.anotar()                set search_path = public, privado;
alter function privado.nueva_cuenta()          set search_path = public, privado;

-- Nadie las ejecuta salvo lo necesario: las políticas corren como el
-- usuario conectado, así que "authenticated" necesita las de permisos.
-- Los triggers no necesitan permiso de ejecución para dispararse.
revoke execute on all functions in schema privado from public, anon, authenticated;
grant execute on function privado.nivel_num(text)         to authenticated;
grant execute on function privado.es_admin()              to authenticated;
grant execute on function privado.mi_legajo()             to authenticated;
grant execute on function privado.puede(text, text, text) to authenticated;
grant execute on function privado.es_de_oficina()         to authenticated;

-- Las funciones que se creen en el futuro en "privado" nacen cerradas.
alter default privileges in schema privado revoke execute on functions from public;
