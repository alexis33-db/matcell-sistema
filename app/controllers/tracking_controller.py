import json
import time

from flask import (
    Blueprint,
    Response,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from app.models import Client, CustomerNotification, ServiceOrder

tracking_bp = Blueprint("tracking", __name__, url_prefix="/seguimiento")


@tracking_bp.route("/", methods=["GET", "POST"])
def tracking_search():
    if request.method == "POST":
        document = request.form.get("document_number", "").strip()
        tracking_code = request.form.get("tracking_code", "").strip().upper()

        client = Client.query.filter_by(document_number=document).first()
        service = (
            ServiceOrder.query.filter_by(
                tracking_code=tracking_code, client_id=client.id if client else None
            )
            .order_by(ServiceOrder.id.desc())
            .first()
        )
        if not client or not service:
            flash("No encontramos un equipo con esos datos.", "danger")
            return redirect(url_for("tracking.tracking_search"))

        return redirect(
            url_for(
                "tracking.tracking_status",
                service_id=service.id,
                token=service.tracking_code,
            )
        )

    return render_template("tracking/search.html")


@tracking_bp.route("/<int:service_id>")
def tracking_status(service_id: int):
    token = request.args.get("token", "")
    service = ServiceOrder.query.get_or_404(service_id)
    if token != (service.tracking_code or ""):
        flash("Codigo de seguimiento invalido.", "danger")
        return redirect(url_for("tracking.tracking_search"))

    notifications = (
        CustomerNotification.query.filter_by(service_order_id=service.id)
        .order_by(CustomerNotification.created_at.desc())
        .all()
    )
    return render_template(
        "tracking/status.html",
        service=service,
        notifications=notifications,
        token=token,
    )


@tracking_bp.route("/stream/<int:service_id>")
def tracking_stream(service_id: int):
    token = request.args.get("token", "")
    service = ServiceOrder.query.get_or_404(service_id)
    if token != (service.tracking_code or ""):
        return Response("unauthorized", status=401)

    def generate():
        last_id = 0
        while True:
            notifications = (
                CustomerNotification.query.filter(
                    CustomerNotification.service_order_id == service_id,
                    CustomerNotification.id > last_id,
                )
                .order_by(CustomerNotification.id.asc())
                .all()
            )

            for item in notifications:
                payload = {
                    "id": item.id,
                    "title": item.title,
                    "message": item.message,
                    "created_at": item.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                    "status": service.status,
                    "location": service.current_location,
                }
                last_id = item.id
                yield f"data: {json.dumps(payload)}\n\n"

            time.sleep(2)

    return Response(generate(), mimetype="text/event-stream")
