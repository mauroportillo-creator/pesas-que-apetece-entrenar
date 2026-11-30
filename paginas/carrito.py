"""Carrito de la compra (historia por asignar, junto con la tienda).

BORRADOR: las formas de pago «Tarjeta» y «Bizum» solo se muestran. No se cobra nada.

PVBPQAE-8 · Usar la tarjeta regalo al comprar una pesa (Elías). Pestaña «🎁 Tarjeta regalo»:
- Premium: escribe el código y pulsa «Aplicar» → ve el precio, el descuento y el total a pagar;
  al pulsar «Pagar», Supabase marca la tarjeta como usada (función usar_tarjeta_regalo(),
  14_usar_tarjeta_regalo.sql) y sale «Compra confirmada». La compra es simulada.
- Tarjeta ya usada: aviso de que ya está canjeada y no se aplica el descuento.
- Plan gratuito: no se puede aplicar ninguna tarjeta; aviso «Hazte Premium y consigue una tarjeta regalo».
"""
import streamlit as st

from comun import cuentas, datos, estilos


def _carrito() -> dict:
    return st.session_state.setdefault("carrito", {})


def anadir(peso_kg: int) -> None:
    _carrito()[peso_kg] = _carrito().get(peso_kg, 0) + 1
    st.toast(f"Mancuernas de {peso_kg} kg añadidas al carrito 🛒")


def cambiar_cantidad(peso_kg: int, cambio: int) -> None:
    nueva = _carrito().get(peso_kg, 0) + cambio
    if nueva <= 0:
        _carrito().pop(peso_kg, None)
    else:
        _carrito()[peso_kg] = nueva


def quitar(peso_kg: int) -> None:
    _carrito().pop(peso_kg, None)


def total_unidades() -> int:
    return sum(_carrito().values())


def _formas_de_pago(total: float, ir_a_seccion) -> None:
    st.subheader("Forma de pago")
    st.caption("🛠️ Compra simulada: no se realiza ningún cobro. "
               "Por ahora solo se puede pagar con la tarjeta regalo.")  # PVBPQAE-8
    tarjeta, bizum, regalo = st.tabs(["💳 Tarjeta", "📱 Bizum", "🎁 Tarjeta regalo"])
    with tarjeta:
        st.text_input("Titular de la tarjeta", placeholder="Nombre y apellidos", disabled=True)
        st.text_input("Número de tarjeta", placeholder="•••• •••• •••• ••••", disabled=True)
        c1, c2 = st.columns(2)
        c1.text_input("Caducidad", placeholder="MM/AA", disabled=True)
        c2.text_input("CVV", placeholder="•••", disabled=True)
        st.button("Pagar", key="pagar_tarjeta", type="primary", use_container_width=True,
                  disabled=True, help="Desactivado: esto es un borrador.")
    with bizum:
        st.text_input("Teléfono asociado a Bizum", placeholder="6•• ••• •••", disabled=True)
        st.caption("Recibirías una notificación en tu app del banco para confirmar el pago.")
        st.button("Pagar", key="pagar_bizum", type="primary", use_container_width=True,
                  disabled=True, help="Desactivado: esto es un borrador.")
    with regalo:
        _pagar_con_tarjeta_regalo(total, ir_a_seccion)  # PVBPQAE-8


# ---------------------------------------------------------------- tarjeta regalo (PVBPQAE-8)
def _aplicar_tarjeta() -> None:
    """Botón «Aplicar»: comprueba el código escrito con la tarjeta de la persona."""
    escrito = st.session_state.get("codigo_regalo", "").strip().upper()
    tarjeta = cuentas.tarjeta_regalo()
    st.session_state.pop("tarjeta_aplicada", None)
    if not escrito:
        st.session_state.aviso_tarjeta = ("error", "Escribe el código de tu tarjeta regalo.")
    elif not tarjeta or escrito != tarjeta["codigo"].upper():
        st.session_state.aviso_tarjeta = ("error", "Ese código no es el de tu tarjeta regalo. "
                                          "Lo encuentras en 💎 Zona Premium.")
    elif tarjeta.get("usada"):  # escenario 2
        st.session_state.aviso_tarjeta = ("warning", f"Tu tarjeta regalo **{tarjeta['codigo']}** "
                                          "ya está canjeada: no se aplica el descuento.")
    else:
        st.session_state.tarjeta_aplicada = True


def _quitar_tarjeta() -> None:
    st.session_state.pop("tarjeta_aplicada", None)


def _pagar(a_pagar: float) -> None:
    """Botón «Pagar»: la tarjeta queda usada en Supabase y la compra se confirma (simulada)."""
    error = cuentas.usar_tarjeta_regalo()
    st.session_state.pop("tarjeta_aplicada", None)
    if error:  # por ejemplo, ya se había usado en otro dispositivo
        st.session_state.aviso_tarjeta = ("warning", error)
        return
    st.session_state.compra_confirmada = (
        f"✅ ¡Compra confirmada! Has pagado **{a_pagar:.2f} €** con el descuento de tu tarjeta "
        "regalo. (Compra simulada: no se ha cobrado nada.)")
    st.session_state.carrito = {}
    st.session_state.pop("codigo_regalo", None)


def _pagar_con_tarjeta_regalo(total: float, ir_a_seccion) -> None:
    if not cuentas.es_premium():  # escenario 3
        st.session_state.pop("tarjeta_aplicada", None)
        st.info("Con el plan gratuito no puedes aplicar ninguna tarjeta. "
                "**Hazte Premium y consigue una tarjeta regalo** de 10 € para la tienda.")
        st.button("💎 Hazte Premium", key="carrito_premium",
                  on_click=ir_a_seccion, args=("suscripcion",))
        return

    tarjeta = cuentas.tarjeta_regalo()
    if st.session_state.get("tarjeta_aplicada") and tarjeta and not tarjeta.get("usada"):
        importe = float(tarjeta["importe"])
        descuento = min(importe, total)
        a_pagar = round(total - descuento, 2)
        st.success(f"Tarjeta **{tarjeta['codigo']}** aplicada.")
        st.markdown(f"Precio de las pesas: **{total:.2f} €**  \n"
                    f"Descuento tarjeta regalo: **−{descuento:.2f} €**")
        st.markdown(f"#### Total a pagar: {a_pagar:.2f} €")
        st.button(f"Pagar {a_pagar:.2f} €", key="pagar_regalo", type="primary",
                  use_container_width=True, on_click=_pagar, args=(a_pagar,))
        st.button("Quitar la tarjeta", type="tertiary", on_click=_quitar_tarjeta)
        return

    st.session_state.pop("tarjeta_aplicada", None)
    st.text_input("Código de la tarjeta regalo", key="codigo_regalo", placeholder="PREMIUM-XXXXXX")
    st.caption("Lo encuentras en 💎 Zona Premium. Se descuenta su importe del total.")
    aviso = st.session_state.pop("aviso_tarjeta", None)
    if aviso:
        (st.warning if aviso[0] == "warning" else st.error)(aviso[1])
    st.button("Aplicar", key="aplicar_tarjeta", use_container_width=True, on_click=_aplicar_tarjeta)


def mostrar(ir_a_seccion) -> None:
    estilos.titulo("🛒 Tu carrito")
    if "compra_confirmada" in st.session_state:  # PVBPQAE-8
        st.success(st.session_state.pop("compra_confirmada"))
    carrito = _carrito()
    if not carrito:
        st.info("Tu carrito está vacío.")
        st.button("Ir a la tienda", type="primary", on_click=ir_a_seccion, args=("tienda",))
        return

    productos = {p["peso_kg"]: p for p in datos.PRODUCTOS}
    total = 0.0
    for peso, cantidad in sorted(carrito.items()):
        p = productos[peso]
        subtotal = p["precio"] * cantidad
        total += subtotal
        with st.container(border=True):
            c1, c2, c3 = st.columns([3, 2, 1], vertical_alignment="center")
            c1.markdown(f"**Pareja de mancuernas de {peso} kg**  \n{p['precio']:.2f} € · {p['nivel']}")
            menos, num, mas = c2.columns(3, vertical_alignment="center")
            menos.button("−", key=f"menos_{peso}", on_click=cambiar_cantidad, args=(peso, -1))
            num.markdown(f"<div style='text-align:center;font-weight:700'>{cantidad}</div>",
                         unsafe_allow_html=True)
            mas.button("+", key=f"mas_{peso}", on_click=cambiar_cantidad, args=(peso, 1))
            c3.button("🗑️", key=f"quitar_{peso}", on_click=quitar, args=(peso,), help="Quitar")
            st.caption(f"Subtotal: {subtotal:.2f} €")

    st.markdown(f"### Total: {total:.2f} €")
    st.button("← Seguir comprando", type="tertiary", on_click=ir_a_seccion, args=("tienda",))
    st.divider()
    _formas_de_pago(round(total, 2), ir_a_seccion)
