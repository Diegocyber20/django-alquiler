from django.urls import path
from . import views

app_name = "tienda" 

urlpatterns = [
    path("", views.index, name="index"),
    path("dashboard/", views.DashboardView.as_view(), name="dashboard"),
    path("reportes/", views.ReportesView.as_view(), name="reportes"),
    
    # Categorias
    path("categorias/", views.CategoriaListView.as_view(), name="categoria_list"),
    path("categorias/nueva/", views.CategoriaCreateView.as_view(), name="categoria_create"),
    path("categorias/<int:pk>/editar/", views.CategoriaUpdateView.as_view(), name="categoria_update"),
    path("categorias/<int:pk>/eliminar/", views.CategoriaDeleteView.as_view(), name="categoria_delete"),
    
    # Peliculas
    path("peliculas/", views.PeliculaListView.as_view(), name="pelicula_list"),
    path("peliculas/nueva/", views.PeliculaCreateView.as_view(), name="pelicula_create"),
    path("peliculas/<int:pk>/", views.PeliculaDetailView.as_view(), name="pelicula_detail"),
    path("peliculas/<int:pk>/editar/", views.PeliculaUpdateView.as_view(), name="pelicula_update"),
    path("peliculas/<int:pk>/eliminar/", views.PeliculaDeleteView.as_view(), name="pelicula_delete"),
    path("peliculas/actualizar-precios/", views.ActualizarPreciosCategoriaView.as_view(), name="actualizar_precios"),
    
    # Clientes
    path("clientes/", views.ClienteListView.as_view(), name="cliente_list"),
    path("clientes/nuevo/", views.ClienteCreateView.as_view(), name="cliente_create"),
    path("clientes/<int:pk>/", views.ClienteDetailView.as_view(), name="cliente_detail"),
    path("clientes/importar/", views.importar_clientes_csv, name="cliente_importar"),
    path("clientes/<int:pk>/editar/", views.ClienteUpdateView.as_view(), name="cliente_update"),
    path("clientes/<int:pk>/eliminar/", views.ClienteDeleteView.as_view(), name="cliente_delete"),
    
    # Alquileres
    path("alquileres/", views.AlquilerListView.as_view(), name="alquiler_list"),
    path("alquileres/nuevo/", views.AlquilerCreateView.as_view(), name="alquiler_create"),
    path("alquileres/cobro-masivo/", views.CobroMasivoView.as_view(), name="cobro_masivo"),
    path("alquileres/<int:pk>/marcar-pagado/", views.MarcarPagadoView.as_view(), name="alquiler_marcar_pagado"),
    
    # Ventas y Caja
    path("ventas/", views.VentasListView.as_view(), name="ventas_list"),
    path("ventas/simular/", views.simular_ventas, name="ventas_simular"),
    path("ventas/exportar/", views.exportar_ventas_csv, name="ventas_exportar_csv"),
    path("caja/cerrar/", views.CierreCajaView.as_view(), name="cierre_caja"),
    
    # Auditoría
    path("auditoria/", views.AuditoriaLogView.as_view(), name="auditoria"), 
]
