-- Pesas que apetece enseñar · Usar la tarjeta regalo al comprar una pesa (PVBPQAE-8, Elías)
-- Pegar en Supabase: SQL Editor > New query > Run   (se puede ejecutar más de una vez)
-- Ejecutar DESPUÉS de 8_suscripcion_premium.sql y 12_cancelar_suscripcion.sql.
--
-- Qué hace:
--   Crea la función usar_tarjeta_regalo(), que es lo que llama el botón «Pagar» de la pestaña
--   «Tarjeta regalo» del carrito cuando se ha aplicado la tarjeta. Marca la tarjeta como usada (columnas «usada»
--   y «fecha_uso», que ya existen) y devuelve el importe del descuento.
--   No crea tablas ni columnas nuevas.
--
-- La web NO puede marcar la tarjeta como usada por su cuenta (no tiene permiso para cambiar la
-- tabla «tarjetas_regalo»): solo esta función, y solo la tarjeta de quien ha iniciado sesión.
-- No hay pago real: la compra es simulada.


create or replace function public.usar_tarjeta_regalo()
returns numeric
language plpgsql
security definer
set search_path = public
as $$
declare
  yo      uuid := auth.uid();
  perfil  record;
  tarjeta record;
begin
  if yo is null then
    raise exception 'Hay que iniciar sesión para usar la tarjeta regalo';
  end if;

  -- Escenario 3: solo con el plan Premium (si canceló, mientras no pase su fecha de fin)
  select plan, fecha_fin_premium into perfil
    from "Registro de usuarios" where auth_id = yo;
  if coalesce(perfil.plan, 'Gratuito') <> 'Premium'
     or perfil.fecha_fin_premium < current_date then
    raise exception 'La tarjeta regalo es solo para el plan Premium';
  end if;

  select id, importe, usada into tarjeta
    from tarjetas_regalo where auth_id = yo
    for update;
  if not found then
    raise exception 'No tienes tarjeta regalo';
  end if;

  -- Escenario 2: una tarjeta solo se puede usar una vez
  if tarjeta.usada then
    raise exception 'Tu tarjeta regalo ya está canjeada';
  end if;

  -- Escenario 1: queda usada
  update tarjetas_regalo
     set usada = true, fecha_uso = now()
   where id = tarjeta.id;

  return tarjeta.importe;
end;
$$;

-- Solo la pueden usar las personas con sesión iniciada
revoke all on function public.usar_tarjeta_regalo() from public, anon;
grant execute on function public.usar_tarjeta_regalo() to authenticated;
