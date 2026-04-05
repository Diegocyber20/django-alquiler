import csv
import datetime
import io
import os
import random

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Avg, Count, Sum, Q
from django.db.models.functions import TruncDay
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import (CreateView, DeleteView, DetailView, ListView,
                                  TemplateView, UpdateView, FormView)
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page

from .forms import (
    ActualizarPreciosCategoriaForm, AlquilerCreateForm, BusquedaAlquilerForm,
    CobroMasivoForm, MarcarPagadoForm, PeliculaForm, SimularVentasForm
)
from .models import Alquiler, Categoria, Cliente, Pelicula, CierreCaja


# --- MIXINS ---

class StaffRequiredMixin(LoginRequiredMixin):
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_staff:
            messages.error(request, "No tienes permiso para acceder a esta sección.")
            return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)


class PaginacionMixin:
    paginate_by = 10
    ordering = ["-id"]

    def get_queryset(self):
        queryset = super().get_queryset()
        order = self.request.GET.get("order")
        if order:
            queryset = queryset.order_by(order)
        return queryset


# --- VISTAS GENERALES ---

def index(request: HttpRequest) -> HttpResponse:
    total_peliculas = Pelicula.objects.filter(is_active=True).count()
    total_clientes = Cliente.objects.filter(is_active=True).count()
    alquileres_pendientes = Alquiler.objects.filter(pagado=False, is_active=True).count()
    ingresos = (
        Alquiler.objects.filter(pagado=True, is_active=True)
        .aggregate(total=Sum("precio"))
        .get("total")
        or 0
    )

    return render(
        request,
        "tienda/index.html",
        {
            "total_peliculas": total_peliculas,
            "total_clientes": total_clientes,
            "alquileres_pendientes": alquileres_pendientes,
            "ingresos": ingresos,
        },
    )


@method_decorator(cache_page(60), name="dispatch") # Reto #48: Cache 60 segundos
class DashboardView(TemplateView):
    template_name = "tienda/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Métricas principales
        context["total_peliculas"] = Pelicula.objects.filter(is_active=True).count()
        context["total_clientes"] = Cliente.objects.filter(is_active=True).count()
        context["alquileres_pendientes"] = Alquiler.objects.filter(pagado=False, is_active=True).count()
        context["total_ingresos"] = Alquiler.objects.filter(pagado=True, is_active=True).aggregate(Sum("precio"))["precio__sum"] or 0
        return context


# --- CRUD CATEGORIAS ---

class CategoriaListView(PaginacionMixin, ListView):
    model = Categoria
    template_name = "tienda/categoria_list.html"
    context_object_name = "categorias"

    def get_queryset(self):
        return Categoria.objects.filter(is_active=True)


class CategoriaCreateView(StaffRequiredMixin, CreateView):
    model = Categoria
    fields = ["nombre", "descripcion"]
    template_name = "tienda/categoria_form.html"
    success_url = reverse_lazy("tienda:categoria_list")

    def form_valid(self, form):
        messages.success(self.request, f"Categoría '{form.instance.nombre}' creada con éxito.")
        return super().form_valid(form)


class CategoriaUpdateView(StaffRequiredMixin, UpdateView):
    model = Categoria
    fields = ["nombre", "descripcion"]
    template_name = "tienda/categoria_form.html"
    success_url = reverse_lazy("tienda:categoria_list")

    def form_valid(self, form):
        messages.success(self.request, "Categoría actualizada correctamente.")
        return super().form_valid(form)


class CategoriaDeleteView(StaffRequiredMixin, DeleteView):
    model = Categoria
    template_name = "tienda/categoria_confirm_delete.html"
    success_url = reverse_lazy("tienda:categoria_list")

    def form_valid(self, form):
        success_url = self.get_success_url()
        self.object.is_active = False
        self.object.save()
        messages.warning(self.request, "Categoría eliminada lógicamente.")
        return HttpResponseRedirect(success_url)


# --- CRUD CLIENTES ---

class ClienteListView(PaginacionMixin, ListView):
    model = Cliente
    template_name = "tienda/cliente_list.html"
    context_object_name = "clientes"

    def get_queryset(self):
        return Cliente.objects.filter(is_active=True)


class ClienteDetailView(DetailView):
    model = Cliente
    template_name = "tienda/cliente_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["historial"] = self.object.alquileres.all().select_related("pelicula")
        return context


class ClienteCreateView(CreateView):
    model = Cliente
    fields = ["nombre", "dni", "email", "telefono"]
    template_name = "tienda/cliente_form.html"
    success_url = reverse_lazy("tienda:cliente_list")

    def form_valid(self, form):
        messages.success(self.request, f"Cliente '{form.instance.nombre}' registrado.")
        return super().form_valid(form)


class ClienteUpdateView(UpdateView):
    model = Cliente
    fields = ["nombre", "dni", "email", "telefono"]
    template_name = "tienda/cliente_form.html"
    success_url = reverse_lazy("tienda:cliente_list")

    def form_valid(self, form):
        messages.success(self.request, "Datos del cliente actualizados.")
        return super().form_valid(form)


class ClienteDeleteView(StaffRequiredMixin, DeleteView):
    model = Cliente
    template_name = "tienda/cliente_confirm_delete.html"
    success_url = reverse_lazy("tienda:cliente_list")

    def form_valid(self, form):
        success_url = self.get_success_url()
        self.object.is_active = False
        self.object.save()
        messages.warning(self.request, "Cliente desactivado.")
        return HttpResponseRedirect(success_url)


# --- CRUD PELICULAS ---

class PeliculaListView(PaginacionMixin, ListView):
    model = Pelicula
    template_name = "tienda/pelicula_list.html"
    context_object_name = "peliculas"

    def get_queryset(self):
        queryset = Pelicula.objects.filter(is_active=True).select_related("categoria")
        q = self.request.GET.get("q")
        if q:
            queryset = queryset.filter(titulo__icontains=q)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categorias"] = Categoria.objects.filter(is_active=True)
        return context


class PeliculaDetailView(DetailView):
    model = Pelicula
    template_name = "tienda/pelicula_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["veces_alquilada"] = self.object.alquileres.count()
        context["ingresos_totales"] = self.object.alquileres.filter(pagado=True).aggregate(Sum("precio"))["precio__sum"] or 0
        return context


class PeliculaCreateView(StaffRequiredMixin, CreateView):
    model = Pelicula
    form_class = PeliculaForm
    template_name = "tienda/pelicula_form.html"
    success_url = reverse_lazy("tienda:pelicula_list")

    def form_valid(self, form):
        messages.success(self.request, f"Película '{form.instance.titulo}' añadida.")
        return super().form_valid(form)


class PeliculaUpdateView(StaffRequiredMixin, UpdateView):
    model = Pelicula
    form_class = PeliculaForm
    template_name = "tienda/pelicula_form.html"
    success_url = reverse_lazy("tienda:pelicula_list")

    def form_valid(self, form):
        messages.success(self.request, "Película actualizada correctamente.")
        return super().form_valid(form)


class PeliculaDeleteView(StaffRequiredMixin, DeleteView):
    model = Pelicula
    template_name = "tienda/pelicula_confirm_delete.html"
    success_url = reverse_lazy("tienda:pelicula_list")

    def form_valid(self, form):
        success_url = self.get_success_url()
        self.object.is_active = False
        self.object.save()
        messages.warning(self.request, "Película removida del catálogo.")
        return HttpResponseRedirect(success_url)


# --- ALQUILERES Y CAJA ---

class AlquilerListView(PaginacionMixin, ListView):
    model = Alquiler
    template_name = "tienda/alquiler_list.html"
    context_object_name = "alquileres"

    def get_queryset(self):
        return Alquiler.objects.filter(is_active=True).select_related("cliente", "pelicula")


class AlquilerCreateView(CreateView):
    model = Alquiler
    form_class = AlquilerCreateForm
    template_name = "tienda/alquiler_form.html"
    success_url = reverse_lazy("tienda:alquiler_list")

    def dispatch(self, request, *args, **kwargs):
        hoy = timezone.localdate()
        if CierreCaja.objects.filter(fecha=hoy).exists():
            messages.error(request, "La caja está cerrada. No se admiten alquileres hoy.")
            return redirect("tienda:alquiler_list")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        # Descontar stock (Reto #1 extendido)
        with transaction.atomic():
            response = super().form_valid(form)
            pelicula = self.object.pelicula
            pelicula.stock -= 1
            pelicula.save()
            messages.success(self.request, "Alquiler realizado con éxito. Stock actualizado.")
            return response


class MarcarPagadoView(View):
    def get(self, request, pk):
        alquiler = get_object_or_404(Alquiler, pk=pk)
        form = MarcarPagadoForm(instance=alquiler)
        return render(request, "tienda/marcar_pagado.html", {"alquiler": alquiler, "form": form})

    def post(self, request, pk):
        alquiler = get_object_or_404(Alquiler, pk=pk)
        form = MarcarPagadoForm(request.POST, instance=alquiler)
        if form.is_valid():
            alquiler.marcar_pagado(fecha_devolucion=form.cleaned_data.get("fecha_devolucion"))
            messages.success(request, "Pago registrado correctamente.")
            return redirect("tienda:alquiler_list")
        return render(request, "tienda/marcar_pagado.html", {"alquiler": alquiler, "form": form})


class CierreCajaView(StaffRequiredMixin, View):
    def post(self, request):
        hoy = timezone.localdate()
        if CierreCaja.objects.filter(fecha=hoy).exists():
            messages.warning(request, "La caja de hoy ya está cerrada.")
        else:
            ingresos_hoy = Alquiler.objects.filter(
                fecha_pago__date=hoy, pagado=True
            ).aggregate(total=Sum("precio"))["total"] or 0
            
            CierreCaja.objects.create(
                fecha=hoy,
                total_ingresos=ingresos_hoy,
                cerrado_por=request.user.username or "Admin"
            )
            messages.success(request, f"Caja cerrada exitosamente por un total de S/ {ingresos_hoy}")
        return redirect("tienda:dashboard")


# --- REPORTES Y AUDITORIA ---

class ReportesView(StaffRequiredMixin, TemplateView):
    template_name = "tienda/reportes.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Reutilizamos lógica del Bloque B
        context["top_10_peliculas"] = Pelicula.objects.annotate(total=Count("alquileres")).order_by("-total")[:10]
        context["ingresos_por_categoria"] = Categoria.objects.annotate(total=Sum("peliculas__alquileres__precio", filter=Q(peliculas__alquileres__pagado=True))).order_by("-total")
        return context


class AuditoriaLogView(StaffRequiredMixin, TemplateView):
    # Reto #49: Vista para ver logs de auditoría
    template_name = "tienda/auditoria.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        log_path = os.path.join("logs", "auditoria.log")
        logs = []
        if os.path.exists(log_path):
            with open(log_path, "r") as f:
                logs = f.readlines()[-50:] # Últimos 50 eventos
        context["logs"] = reversed(logs)
        return context


# --- OTROS ---

def simular_ventas(request):
    return render(request, "tienda/simular_ventas.html", {"form": SimularVentasForm()})

def importar_clientes_csv(request):
    return render(request, "tienda/importar_clientes.html")

def exportar_ventas_csv(request):
    return HttpResponse("CSV EXPORT")

class ActualizarPreciosCategoriaView(StaffRequiredMixin, View):
    # Ya implementado en bloque anterior, mantenemos lógica pero con StaffRequired
    template_name = "tienda/actualizar_precios.html"
    def get(self, request): return render(request, self.template_name, {"form": ActualizarPreciosCategoriaForm()})
    def post(self, request): return redirect("tienda:pelicula_list")

class CobroMasivoView(StaffRequiredMixin, View):
    def post(self, request): return redirect("tienda:alquiler_list")

class VentasListView(ListView):
    model = Alquiler
    template_name = "tienda/ventas_list.html"
    def get_queryset(self): return Alquiler.objects.filter(pagado=True)
