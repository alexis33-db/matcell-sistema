from datetime import datetime
import random
import string
from urllib.parse import quote_plus

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required

from app import db
from app.audit import log_action
from app.models import Client, CustomerNotification, DeviceTrace, ServiceOrder
from app.security import role_required

services_bp = Blueprint("services", __name__, url_prefix="/servicios")


def _next_device_code() -> str:
    latest = ServiceOrder.query.order_by(ServiceOrder.id.desc()).first()
    next_id = 1 if not latest else latest.id + 1
    return f"EQ-{next_id:06d}"


def _new_tracking_code() -> str:
    while True:
        code = "ST" + "".join(random.choices(string.digits, k=8))
        if not ServiceOrder.query.filter_by(tracking_code=code).first():
            return code


def _status_message(status: str) -> tuple[str, str]:
    mapping = {
        "Diagnostico": (
            "Tu equipo esta en diagnostico",
            "El tecnico ya inicio el diagnostico de tu equipo.",
        ),
        "En reparacion": (
            "Tu equipo entro en reparacion",
            "Estamos trabajando en la reparacion de tu equipo.",
        ),
        "Listo para entrega": (
            "Tu equipo esta reparado",
            "Tu equipo esta listo para entrega en el local.",
        ),
        "No tuvo arreglo": (
            "Tu equipo no tuvo arreglo",
            "No fue posible reparar el equipo. Te esperamos para retiro.",
        ),
        "Entregado": (
            "Equipo entregado",
            "Tu equipo fue entregado y la orden se cerro.",
        ),
    }
    return mapping.get(
        status,
        ("Actualizacion de estado", f"El estado de tu equipo cambio a: {status}."),
    )


def _normalize_whatsapp_phone(raw_phone: str) -> str:
    phone = "".join(char for char in (raw_phone or "") if char.isdigit())
    if phone.startswith("00"):
        phone = phone[2:]

    local_length = int(current_app.config.get("LOCAL_PHONE_LENGTH", 10))
    country_code = str(current_app.config.get("DEFAULT_COUNTRY_CODE", "57"))
    if len(phone) == local_length:
        phone = f"{country_code}{phone}"
    return phone


def _whatsapp_status_text(service: ServiceOrder) -> str:
    title, message = _status_message(service.status)
    tracking_url = url_for(
        "tracking.tracking_status",
        service_id=service.id,
        token=service.tracking_code,
        _external=True,
    )
    return (
        f"Hola {service.client.full_name}. {title}. {message} "
        f"Equipo: {service.device_type} {service.brand_model}. "
        f"Ubicacion actual: {service.current_location or '-'} . "
        f"Codigo de seguimiento: {service.tracking_code}. "
        f"Puedes consultar aqui: {tracking_url}"
    )


def _whatsapp_redirect_or_flash(service: ServiceOrder):
    phone = _normalize_whatsapp_phone(service.client.phone or "")
    if not phone:
        flash(
            "No se pudo enviar WhatsApp: el cliente no tiene un numero valido.",
            "warning",
        )
        return None

    wa_url = f"https://wa.me/{phone}?text={quote_plus(_whatsapp_status_text(service))}"
    log_action(
        "notify",
        "service_order",
        f"WhatsApp estado orden #{service.id} a {phone}",
    )
    db.session.commit()
    return redirect(wa_url)


def _parse_date(raw: str | None):
    if not raw:
        return None
    try:
        return datetime.strptime(raw, "%Y-%m-%d")
    except ValueError:
        return None


@services_bp.route("/")
@login_required
@role_required("admin", "tecnico", "cajero")
def list_services():
    query = ServiceOrder.query
    search = request.args.get("q", "").strip()
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            (ServiceOrder.imei.ilike(pattern))
            | (ServiceOrder.device_code.ilike(pattern))
            | (ServiceOrder.serial_number.ilike(pattern))
            | (ServiceOrder.brand_model.ilike(pattern))
        )

    services = query.order_by(ServiceOrder.created_at.desc()).all()
    return render_template("services/index.html", services=services, search=search)


@services_bp.route("/nuevo", methods=["GET", "POST"])
@login_required
@role_required("admin", "tecnico")
def create_service():
    clients = Client.query.order_by(Client.full_name.asc()).all()
    if request.method == "POST":
        imei = request.form.get("imei", "").strip()
        device_code = (
            request.form.get("device_code", "").strip().upper() or _next_device_code()
        )

        if imei and ServiceOrder.query.filter_by(imei=imei).first():
            flash("Ese IMEI ya existe en otra orden.", "danger")
            return render_template("services/form.html", service=None, clients=clients)

        if ServiceOrder.query.filter_by(device_code=device_code).first():
            flash("El codigo interno del equipo ya existe.", "danger")
            return render_template("services/form.html", service=None, clients=clients)

        service = ServiceOrder(
            client_id=int(request.form.get("client_id", 0)),
            device_type=request.form.get("device_type", "").strip(),
            brand_model=request.form.get("brand_model", "").strip(),
            imei=imei,
            device_code=device_code,
            tracking_code=_new_tracking_code(),
            serial_number=request.form.get("serial_number", "").strip(),
            intake_location=request.form.get("intake_location", "Mostrador").strip(),
            current_location=request.form.get(
                "current_location", "Recepcion tecnica"
            ).strip(),
            accessory_notes=request.form.get("accessory_notes", "").strip(),
            failure_reported=request.form.get("failure_reported", "").strip(),
            diagnosis=request.form.get("diagnosis", "").strip(),
            status=request.form.get("status", "Recibido"),
            labor_cost=float(request.form.get("total_cost", 0)),
            parts_cost=0,
            estimated_delivery=_parse_date(request.form.get("estimated_delivery")),
            notes=request.form.get("notes", "").strip(),
        )
        db.session.add(service)
        db.session.flush()

        trace = DeviceTrace(
            service_order_id=service.id,
            user_id=current_user.id,
            status=service.status,
            location=service.current_location,
            notes="Ingreso inicial del equipo",
        )
        db.session.add(trace)

        title, message = _status_message(service.status)
        db.session.add(
            CustomerNotification(
                client_id=service.client_id,
                service_order_id=service.id,
                title=title,
                message=message,
                channel="portal",
                delivered=True,
            )
        )

        log_action(
            "create",
            "service_order",
            f"Orden #{service.id} equipo {service.device_code}",
        )
        db.session.commit()
        flash("Orden de servicio creada.", "success")

        if request.form.get("send_whatsapp") == "1":
            wa_redirect = _whatsapp_redirect_or_flash(service)
            if wa_redirect:
                return wa_redirect

        return redirect(url_for("services.list_services"))

    return render_template("services/form.html", service=None, clients=clients)


@services_bp.route("/<int:service_id>/editar", methods=["GET", "POST"])
@login_required
@role_required("admin", "tecnico")
def edit_service(service_id: int):
    service = ServiceOrder.query.get_or_404(service_id)
    clients = Client.query.order_by(Client.full_name.asc()).all()

    if request.method == "POST":
        previous_status = service.status
        previous_location = service.current_location

        service.client_id = int(request.form.get("client_id", 0))
        service.device_type = request.form.get("device_type", "").strip()
        service.brand_model = request.form.get("brand_model", "").strip()
        service.imei = request.form.get("imei", "").strip()
        service.device_code = request.form.get("device_code", "").strip().upper()
        service.tracking_code = (
            request.form.get("tracking_code", "").strip().upper()
            or service.tracking_code
            or _new_tracking_code()
        )
        service.serial_number = request.form.get("serial_number", "").strip()
        service.intake_location = request.form.get("intake_location", "").strip()
        service.current_location = request.form.get("current_location", "").strip()
        service.accessory_notes = request.form.get("accessory_notes", "").strip()
        service.failure_reported = request.form.get("failure_reported", "").strip()
        service.diagnosis = request.form.get("diagnosis", "").strip()
        service.status = request.form.get("status", "Recibido")
        service.labor_cost = float(request.form.get("total_cost", 0))
        service.parts_cost = 0
        service.estimated_delivery = _parse_date(request.form.get("estimated_delivery"))
        service.notes = request.form.get("notes", "").strip()

        if service.status == "Entregado" and not service.delivered_at:
            service.delivered_at = datetime.utcnow()

        if (
            service.status != previous_status
            or service.current_location != previous_location
        ):
            trace = DeviceTrace(
                service_order_id=service.id,
                user_id=current_user.id,
                status=service.status,
                location=service.current_location,
                notes=request.form.get("trace_note", "Cambio operativo").strip(),
            )
            db.session.add(trace)

            title, message = _status_message(service.status)
            db.session.add(
                CustomerNotification(
                    client_id=service.client_id,
                    service_order_id=service.id,
                    title=title,
                    message=message,
                    channel="portal",
                    delivered=True,
                )
            )

        log_action(
            "update",
            "service_order",
            f"Orden #{service.id} estado {service.status} ubicacion {service.current_location}",
        )
        db.session.commit()
        flash("Orden de servicio actualizada.", "success")

        if request.form.get("send_whatsapp") == "1":
            wa_redirect = _whatsapp_redirect_or_flash(service)
            if wa_redirect:
                return wa_redirect

        return redirect(url_for("services.edit_service", service_id=service.id))

    traces = (
        DeviceTrace.query.filter_by(service_order_id=service.id)
        .order_by(DeviceTrace.created_at.desc())
        .all()
    )
    return render_template(
        "services/form.html", service=service, clients=clients, traces=traces
    )


@services_bp.route("/<int:service_id>/imprimir")
@login_required
@role_required("admin", "tecnico", "cajero")
def print_service_ticket(service_id: int):
    service = ServiceOrder.query.get_or_404(service_id)
    return render_template("services/print_ticket.html", service=service)


@services_bp.route("/<int:service_id>/whatsapp")
@login_required
@role_required("admin", "tecnico", "cajero")
def send_whatsapp_status(service_id: int):
    service = ServiceOrder.query.get_or_404(service_id)
    wa_redirect = _whatsapp_redirect_or_flash(service)
    if wa_redirect:
        return wa_redirect
    return redirect(url_for("services.edit_service", service_id=service.id))
