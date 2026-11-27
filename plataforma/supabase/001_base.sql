-- =====================================================================
-- Plataforma LYSI · 001 · Base común
-- Maestros (áreas, flotas, personas, unidades, clientes), usuarios,
-- permisos por área y registro de cambios.
--
-- Se corre UNA vez, entero, en Supabase → SQL Editor → New query → Run.
-- No lleva datos del personal: las personas se cargan después, con la
-- base ya protegida.
-- =====================================================================


-- ---------------------------------------------------------------------
-- 1. Maestros
-- ---------------------------------------------------------------------

create table public.areas (
  id      text primary key,               -- 'admin-control', 'rrhh', ...
  nombre  text not null,
  orden   int  not null default 0
);

insert into public.areas (id, nombre, orden) values
  ('admin-control', 'Administración y control', 1),
  ('rrhh',          'Recursos humanos',         2),
  ('trafico',       'Tráfico',                  3),
  ('jefatura',      'Jefatura',                 4),
  ('mi-espacio',    'Mi espacio',               5);

create table public.flotas (
  id      serial primary key,
  nombre  text not null unique,
  activa  boolean not null default true
);

insert into public.flotas (nombre) values ('Tanque de acero'), ('YPF');

create table public.personas (
  legajo         int  primary key,
  apellido_nombre text not null,           -- "Apellido, Nombre"
  sector         text not null,            -- Choferes, Administración, Lavadero, ...
  puesto         text,
  flota_id       int  references public.flotas(id),
  fecha_ingreso  date,
  fecha_baja     date,
  creado         timestamptz not null default now()
);

create table public.unidades (
  patente   text primary key,              -- sin espacios ni guiones: AE162MR
  flota_id  int  references public.flotas(id),
  tipo      text,                          -- tractor, semirremolque, ...
  activa    boolean not null default true,
  constraint patente_limpia check (patente = upper(patente) and patente !~ '[^A-Z0-9]')
);

create table public.clientes (
  id          serial primary key,
  nombre      text not null unique,
  portal_url  text,                        -- nunca usuario ni contraseña del portal
  activo      boolean not null default true
);


-- ---------------------------------------------------------------------
-- 2. Usuarios y permisos
-- ---------------------------------------------------------------------

-- Una fila por cada cuenta de Supabase Auth. Nace inactiva: hasta que el
-- administrador del sistema la activa y le da permisos, no ve nada.
create table public.usuarios (
  id        uuid primary key references auth.users(id) on delete cascade,
  mail      text not null unique,
  nombre    text,
  legajo    int  references public.personas(legajo),   -- si es empleado de LYSI
  activo    boolean not null default false,
  es_admin  boolean not null default false              -- administra usuarios y permisos
);

-- nivel: ver < cargar < aprobar. seccion '*' = todas las secciones del área.
create table public.permisos (
  usuario_id  uuid not null references public.usuarios(id) on delete cascade,
  area_id     text not null references public.areas(id),
  seccion     text not null default '*',
  nivel       text not null check (nivel in ('ver', 'cargar', 'aprobar')),
  primary key (usuario_id, area_id, seccion)
);


-- ---------------------------------------------------------------------
-- 3. Registro de cambios (quién cargó qué y cuándo)
-- ---------------------------------------------------------------------

create table public.movimientos (
  id        bigserial primary key,
  cuando    timestamptz not null default now(),
  quien     uuid default auth.uid(),
  tabla     text not null,
  accion    text not null,                 -- INSERT, UPDATE, DELETE
  antes     jsonb,
  despues   jsonb
);


-- ---------------------------------------------------------------------
-- 4. Funciones de permisos
--    security definer: leen usuarios/permisos sin depender de las
--    políticas de esas tablas (evita que una política se llame a sí misma).
-- ---------------------------------------------------------------------

create function public.nivel_num(n text) returns int
language sql immutable as $$
  select case n when 'ver' then 1 when 'cargar' then 2 when 'aprobar' then 3 else 0 end
$$;

create function public.es_admin() returns boolean
language sql stable security definer set search_path = public as $$
  select coalesce((select u.es_admin from usuarios u where u.id = auth.uid() and u.activo), false)
$$;

create function public.mi_legajo() returns int
language sql stable security definer set search_path = public as $$
  select u.legajo from usuarios u where u.id = auth.uid() and u.activo
$$;

-- ¿El usuario actual tiene al menos `nivel` en `area` (y en `seccion`, si se indica)?
-- Ser administrador del sistema NO da acceso a las áreas: solo a usuarios y permisos.
create function public.puede(area text, nivel text, seccion text default '*') returns boolean
language sql stable security definer set search_path = public as $$
  select exists (
    select 1
    from permisos p
    join usuarios u on u.id = p.usuario_id
    where u.id = auth.uid()
      and u.activo
      and p.area_id = area
      and (p.seccion = '*' or p.seccion = puede.seccion)
      and nivel_num(p.nivel) >= nivel_num(puede.nivel)
  )
$$;

-- ¿Trabaja en alguna área de oficina? (todas menos Mi espacio)
create function public.es_de_oficina() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (
    select 1 from permisos p join usuarios u on u.id = p.usuario_id
    where u.id = auth.uid() and u.activo and p.area_id <> 'mi-espacio'
  )
$$;


-- ---------------------------------------------------------------------
-- 5. Seguridad por fila (RLS): sin política, nadie ve nada.
-- ---------------------------------------------------------------------

alter table public.areas       enable row level security;
alter table public.flotas      enable row level security;
alter table public.personas    enable row level security;
alter table public.unidades    enable row level security;
alter table public.clientes    enable row level security;
alter table public.usuarios    enable row level security;
alter table public.permisos    enable row level security;
alter table public.movimientos enable row level security;

-- Áreas y flotas: las ve cualquier usuario activo; las cambia el administrador.
create policy areas_ver   on public.areas  for select to authenticated using (public.es_admin() or public.es_de_oficina() or public.mi_legajo() is not null);
create policy areas_admin on public.areas  for all    to authenticated using (public.es_admin()) with check (public.es_admin());
create policy flotas_ver   on public.flotas for select to authenticated using (public.es_admin() or public.es_de_oficina() or public.mi_legajo() is not null);
create policy flotas_admin on public.flotas for all    to authenticated using (public.es_admin()) with check (public.es_admin());

-- Personas: la ve la oficina; cada empleado ve solo la suya. La carga RRHH.
create policy personas_ver   on public.personas for select to authenticated
  using (public.es_de_oficina() or legajo = public.mi_legajo());
create policy personas_alta  on public.personas for insert to authenticated with check (public.puede('rrhh', 'cargar'));
create policy personas_cambio on public.personas for update to authenticated
  using (public.puede('rrhh', 'cargar')) with check (public.puede('rrhh', 'cargar'));
-- Sin política de borrado: una persona se da de baja con fecha_baja, no se borra.

-- Unidades: la ve la oficina; la carga Administración y control.
create policy unidades_ver    on public.unidades for select to authenticated using (public.es_de_oficina());
create policy unidades_cargar on public.unidades for all    to authenticated
  using (public.puede('admin-control', 'cargar')) with check (public.puede('admin-control', 'cargar'));

-- Clientes: los ve la oficina; los carga RRHH (habilitaciones).
create policy clientes_ver    on public.clientes for select to authenticated using (public.es_de_oficina());
create policy clientes_cargar on public.clientes for all    to authenticated
  using (public.puede('rrhh', 'cargar')) with check (public.puede('rrhh', 'cargar'));

-- Usuarios y permisos: cada uno ve los suyos; el administrador ve y cambia todos.
create policy usuarios_ver   on public.usuarios for select to authenticated using (id = auth.uid() or public.es_admin());
create policy usuarios_admin on public.usuarios for update to authenticated using (public.es_admin()) with check (public.es_admin());
create policy permisos_ver   on public.permisos for select to authenticated using (usuario_id = auth.uid() or public.es_admin());
create policy permisos_admin on public.permisos for all    to authenticated using (public.es_admin()) with check (public.es_admin());

-- Registro de cambios: solo lectura para el administrador; lo escribe el trigger.
create policy movimientos_ver on public.movimientos for select to authenticated using (public.es_admin());


-- ---------------------------------------------------------------------
-- 6. Triggers
-- ---------------------------------------------------------------------

-- Cada cuenta nueva de Auth crea su fila en usuarios (inactiva, sin permisos).
create function public.nueva_cuenta() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  insert into usuarios (id, mail) values (new.id, new.email);
  return new;
end $$;

create trigger al_crear_cuenta
  after insert on auth.users
  for each row execute function public.nueva_cuenta();

-- Anota cada alta, cambio y baja en movimientos.
create function public.anotar() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  insert into movimientos (tabla, accion, antes, despues)
  values (tg_table_name, tg_op,
          case when tg_op in ('UPDATE', 'DELETE') then to_jsonb(old) end,
          case when tg_op in ('INSERT', 'UPDATE') then to_jsonb(new) end);
  return coalesce(new, old);
end $$;

create trigger anotar_personas after insert or update or delete on public.personas for each row execute function public.anotar();
create trigger anotar_unidades after insert or update or delete on public.unidades for each row execute function public.anotar();
create trigger anotar_clientes after insert or update or delete on public.clientes for each row execute function public.anotar();
create trigger anotar_usuarios after insert or update or delete on public.usuarios for each row execute function public.anotar();
create trigger anotar_permisos after insert or update or delete on public.permisos for each row execute function public.anotar();
