import csv
import datetime
import io
import random

from django.contrib import messages
from django.db.models import Count, Sum
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import (CreateView, DeleteView, ListView,
                                  TemplateView, UpdateView)

from .forms import AlquilerCreateForm, MarcarPagadoForm, SimularVentasForm
from .models import Alquiler, Categoria, Cliente, Pelicula


def index(request: HttpRequest) -> HttpResponse:
    total_peliculas = Pelicula.objects.count()
    total_clientes = Cliente.objects.count()
    alquileres_pendientes = Alquiler.objects.filter(pagado=False).count()
    ingresos = (
        Alquiler.objects.filter(pagado=True)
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


class DashboardView(TemplateView):
    # Reto #37: TemplateView de dashboard con KPIs
    template_name = "tienda/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["total_peliculas"] = Pelicula.objects.count()
        context["total_clientes"] = Cliente.objects.count()
        context["alquileres_pendientes"] = Alquiler.objects.filter(pagado=False).count()
        context["total_ingresos"] = Alquiler.objects.filter(pagado=True).aggregate(Sum("precio"))["precio__sum"] or 0
        
        # Datos extra para gráficos/KPIs
        context["top_peliculas"] = Pelicula.objects.annotate(num_alquileres=Count("alquileres")).order_by("-num_alquileres")[:5]
        context["ultimos_alquileres"] = Alquiler.objects.select_related("cliente", "pelicula").order_by("-fecha_alquiler")[:5]
        
        return context


class CategoriaListView(ListView):
    model = Categoria
    template_name = "tienda/categoria_list.html"
    context_object_name = "categorias"


class CategoriaCreateView(CreateView):
    model = Categoria
    form_class = None  # se usa el form del modelo con campos del template
    fields = ["nombre", "descripcion"]
    template_name = "tienda/categoria_form.html"
    success_url = reverse_lazy("categoria_list")


class CategoriaUpdateView(UpdateView):
    model = Categoria
    form_class = None
    fields = ["nombre", "descripcion"]
    template_name = "tienda/categoria_form.html"
    success_url = reverse_lazy("categoria_list")


class CategoriaDeleteView(DeleteView):
    model = Categoria
    template_name = "tienda/categoria_confirm_delete.html"
    success_url = reverse_lazy("categoria_list")


class ClienteListView(ListView):
    model = Cliente
    template_name = "tienda/cliente_list.html"
    context_object_name = "clientes"


class ClienteCreateView(CreateView):
    model = Cliente
    fields = ["nombre", "email", "telefono"]
    template_name = "tienda/cliente_form.html"
    success_url = reverse_lazy("cliente_list")


class ClienteUpdateView(UpdateView):
    model = Cliente
    fields = ["nombre", "email", "telefono"]
    template_name = "tienda/cliente_form.html"
    success_url = reverse_lazy("cliente_list")


class ClienteDeleteView(DeleteView):
    model = Cliente
    template_name = "tienda/cliente_confirm_delete.html"
    success_url = reverse_lazy("cliente_list")


class PeliculaListView(ListView):
    model = Pelicula
    template_name = "tienda/pelicula_list.html"
    context_object_name = "peliculas"


class PeliculaCreateView(CreateView):
    model = Pelicula
    fields = ["titulo", "anio", "categoria", "precio_alquiler", "disponible"]
    template_name = "tienda/pelicula_form.html"
    success_url = reverse_lazy("pelicula_list")


class PeliculaUpdateView(UpdateView):
    model = Pelicula
    fields = ["titulo", "anio", "categoria", "precio_alquiler", "disponible"]
    template_name = "tienda/pelicula_form.html"
    success_url = reverse_lazy("pelicula_list")


class PeliculaDeleteView(DeleteView):
    model = Pelicula
    template_name = "tienda/pelicula_confirm_delete.html"
    success_url = reverse_lazy("pelicula_list")


class AlquilerCreateView(CreateView):
    model = Alquiler
    form_class = AlquilerCreateForm
    template_name = "tienda/alquiler_form.html"
    success_url = reverse_lazy("alquiler_list")

    def post(self, request, *args, **kwargs):
        # Reto #67: Protección de tasa básica (simple, en sesión)
        # Evitar envíos duplicados en menos de 5 segundos
        ultimo_envio = request.session.get("ultimo_envio_alquiler")
        ahora = timezone.now().timestamp()
        
        if ultimo_envio and (ahora - ultimo_envio) < 5:
            messages.error(request, "Por favor, espera unos segundos antes de realizar otro alquiler.")
            return render(request, self.template_name, {"form": self.get_form()})
        
        request.session["ultimo_envio_alquiler"] = ahora
        return super().post(request, *args, **kwargs)


class AlquilerListView(ListView):
    model = Alquiler
    template_name = "tienda/alquiler_list.html"
    context_object_name = "alquileres"
    paginate_by = 20

    def get_queryset(self):
        qs = super().get_queryset().select_related("cliente", "pelicula", "pelicula__categoria")
        pagado = self.request.GET.get("pagado")
        if pagado == "1":
            qs = qs.filter(pagado=True)
        elif pagado == "0":
            qs = qs.filter(pagado=False)
        return qs


class MarcarPagadoView(View):
    template_name = "tienda/marcar_pagado.html"

    def get(self, request: HttpRequest, pk: int) -> HttpResponse:
        alquiler = get_object_or_404(Alquiler, pk=pk)
        form = MarcarPagadoForm()
        return render(request, self.template_name, {"alquiler": alquiler, "form": form})

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        alquiler = get_object_or_404(Alquiler, pk=pk)
        form = MarcarPagadoForm(request.POST)
        if form.is_valid():
            alquiler.marcar_pagado(fecha_devolucion=form.cleaned_data.get("fecha_devolucion"))
            return redirect("alquiler_list")
        return render(request, self.template_name, {"alquiler": alquiler, "form": form})


class VentasListView(ListView):
    model = Alquiler
    template_name = "tienda/ventas_list.html"
    context_object_name = "ventas"

    def get_queryset(self):
        qs = (
            Alquiler.objects.filter(pagado=True)
            .select_related("cliente", "pelicula", "pelicula__categoria")
            .order_by("-fecha_alquiler")
        )
        categoria_id = self.request.GET.get("categoria")
        if categoria_id:
            qs = qs.filter(pelicula__categoria_id=categoria_id)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["total_ingresos"] = self.get_queryset().aggregate(total=Sum("precio")).get("total") or 0
        ctx["categorias"] = Categoria.objects.all()
        ctx["categoria_seleccionada"] = self.request.GET.get("categoria")
        return ctx


def simular_ventas(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        form = SimularVentasForm(request.POST)
        if form.is_valid():
            numero = form.cleaned_data["numero_ventas"]
            desde = form.cleaned_data["desde"]
            hasta = form.cleaned_data["hasta"]
            p_min = float(form.cleaned_data["precio_min"])
            p_max = float(form.cleaned_data["precio_max"])

            clientes = list(Cliente.objects.all())
            peliculas = list(Pelicula.objects.all())

            if not clientes or not peliculas:
                return render(
                    request,
                    "tienda/simular_ventas.html",
                    {"form": form, "error": "Necesitas al menos 1 cliente y 1 película para simular."},
                )

            # Generamos fechas aleatorias en el rango.
            alquileres_creados = 0
            delta_dias = (hasta - desde).days if hasta >= desde else 0

            for _ in range(numero):
                cliente = random.choice(clientes)
                pelicula = random.choice(peliculas)

                offset = random.randint(0, max(delta_dias, 0))
                fecha_alquiler = desde + datetime.timedelta(days=offset)

                # Generar precio aleatorio dentro del rango
                precio_random = round(random.uniform(p_min, p_max), 2)

                # En esta versión simple, una "venta" es un alquiler marcado como pagado.
                fecha_devolucion = fecha_alquiler + datetime.timedelta(days=random.randint(0, 7))
                Alquiler.objects.create(
                    cliente=cliente,
                    pelicula=pelicula,
                    fecha_alquiler=fecha_alquiler,
                    pagado=True,
                    fecha_devolucion=fecha_devolucion,
                    precio=precio_random,
                )
                alquileres_creados += 1

            return redirect("ventas_list")
    else:
        form = SimularVentasForm(
            initial={
                "numero_ventas": 10,
                "desde": timezone.localdate(),
                "hasta": timezone.localdate(),
            }
        )

    return render(request, "tienda/simular_ventas.html", {"form": form})


def exportar_ventas_csv(request: HttpRequest) -> HttpResponse:
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="ventas.csv"'

    writer = csv.writer(response)
    writer.writerow(["Fecha", "Cliente", "Pelicula", "Categoria", "Precio"])

    ventas = Alquiler.objects.filter(pagado=True).select_related("cliente", "pelicula", "pelicula__categoria")

    for v in ventas:
        writer.writerow([
            v.fecha_alquiler,
            v.cliente.nombre,
            v.pelicula.titulo,
            v.pelicula.categoria.nombre,
            v.precio
        ])

    return response


def importar_clientes_csv(request: HttpRequest) -> HttpResponse:
    # Reto #29: Importar clientes desde CSV con validaciones
    if request.method == "POST":
        csv_file = request.FILES.get("file")
        if not csv_file:
            messages.error(request, "Por favor, sube un archivo CSV.")
            return redirect("cliente_list")

        if not csv_file.name.endswith(".csv"):
            messages.error(request, "El archivo debe ser un CSV.")
            return redirect("cliente_list")

        data_set = csv_file.read().decode("UTF-8")
        io_string = io.StringIO(data_set)
        next(io_string) # Omitir encabezado

        creados = 0
        errores = 0

        for row in csv.reader(io_string, delimiter=","):
            if len(row) < 3:
                errores += 1
                continue
            
            nombre, email, telefono = row[0], row[1], row[2]
            
            # Validación simple: nombre no vacío
            if not nombre.strip():
                errores += 1
                continue

            try:
                Cliente.objects.get_or_create(
                    nombre=nombre,
                    email=email,
                    defaults={"telefono": telefono}
                )
                creados += 1
            except Exception:
                errores += 1

        messages.success(request, f"Se importaron {creados} clientes. Errores: {errores}")
        return redirect("cliente_list")

    return render(request, "tienda/importar_clientes.html")

