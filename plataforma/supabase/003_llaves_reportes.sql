-- =====================================================================
-- Plataforma LYSI · 003 · Llaves de los informes de Reportes (puente)
-- Guarda, por informe, el mail de la plataforma habilitado en Reportes y la
-- contraseña del informe. Así la plataforma abre el informe sin que la
-- persona escriba nada. Puente hasta que los informes pasen a la base (Fase 3).
--
-- Solo la LEE quien tiene permiso en Administración y control (toda el área
-- o la sección de ese informe). NADIE la escribe desde la app: se carga y se
-- cambia solo desde el SQL Editor de Supabase (o por Claude con el conector).
-- =====================================================================

create table public.llaves_reportes (
  reporte     text primary key check (reporte in ('combustible', 'gastos')),
  mail        text not null,              -- mail de la plataforma habilitado en «Quién puede entrar»
  clave       text not null,              -- contraseña del informe
  actualizada timestamptz not null default now()
);

alter table public.llaves_reportes enable row level security;

revoke all on public.llaves_reportes from anon;
revoke insert, update, delete, truncate, references, trigger on public.llaves_reportes from authenticated;
grant select on public.llaves_reportes to authenticated;

create policy llaves_ver on public.llaves_reportes for select to authenticated
  using (privado.puede('admin-control', 'ver', reporte));

-- Cada cambio de llave queda en el registro, sin la contraseña.
create function privado.anotar_llave() returns trigger
language plpgsql security definer set search_path = public, privado as $$
begin
  insert into movimientos (tabla, accion, antes, despues)
  values ('llaves_reportes', tg_op,
          case when tg_op in ('UPDATE', 'DELETE') then jsonb_build_object('reporte', old.reporte, 'mail', old.mail) end,
          case when tg_op in ('INSERT', 'UPDATE') then jsonb_build_object('reporte', new.reporte, 'mail', new.mail) end);
  return coalesce(new, old);
end $$;
revoke execute on function privado.anotar_llave() from public, anon, authenticated;

create trigger anotar_llaves after insert or update or delete on public.llaves_reportes
  for each row execute function privado.anotar_llave();
