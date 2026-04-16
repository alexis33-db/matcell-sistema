from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required

from app import db
from app.audit import log_action
from app.models import Client
from app.security import role_required

clients_bp = Blueprint("clients", __name__, url_prefix="/clientes")


@clients_bp.route("/")
@login_required
@role_required("admin", "cajero", "tecnico")
def list_clients():
    clients = Client.query.order_by(Client.created_at.desc()).all()
    return render_template("clients/index.html", clients=clients)


@clients_bp.route("/nuevo", methods=["GET", "POST"])
@login_required
@role_required("admin", "cajero")
def create_client():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        document_number = request.form.get("document_number", "").strip()
        phone = request.form.get("phone", "").strip()

        if not full_name or not document_number or not phone:
            flash("Nombre, documento y telefono son obligatorios.", "danger")
            return render_template("clients/form.html", client=None)

        if Client.query.filter_by(document_number=document_number).first():
            flash("Ya existe un cliente con ese documento.", "danger")
            return render_template("clients/form.html", client=None)

        client = Client(
            full_name=full_name,
            document_number=document_number,
            phone=phone,
            email=request.form.get("email", "").strip(),
            address=request.form.get("address", "").strip(),
        )
        db.session.add(client)
        log_action("create", "client", f"Cliente {client.document_number}")
        db.session.commit()
        flash("Cliente creado correctamente.", "success")
        return redirect(url_for("clients.list_clients"))

    return render_template("clients/form.html", client=None)


@clients_bp.route("/<int:client_id>/editar", methods=["GET", "POST"])
@login_required
@role_required("admin", "cajero")
def edit_client(client_id: int):
    client = Client.query.get_or_404(client_id)
    if request.method == "POST":
        client.full_name = request.form.get("full_name", "").strip()
        client.document_number = request.form.get("document_number", "").strip()
        client.phone = request.form.get("phone", "").strip()
        client.email = request.form.get("email", "").strip()
        client.address = request.form.get("address", "").strip()
        log_action("update", "client", f"Cliente {client.document_number}")
        db.session.commit()
        flash("Cliente actualizado.", "success")
        return redirect(url_for("clients.list_clients"))

    return render_template("clients/form.html", client=client)
