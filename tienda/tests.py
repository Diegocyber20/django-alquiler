from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from .models import Pelicula, Categoria, Cliente, Alquiler

class AlquilerIntegracionTest(TestCase):
    # Reto #84: Tests de integración para el flujo: crear alquiler -> pagar -> venta
    
    def setUp(self):
        self.categoria = Categoria.objects.create(nombre="Acción")
        self.pelicula = Pelicula.objects.create(
            titulo="Matrix",
            anio=1999,
            categoria=self.categoria,
            precio_alquiler=10.00
        )
        self.cliente = Cliente.objects.create(
            nombre="Diego Canaquiri",
            email="diego@ejemplo.com"
        )

    def test_flujo_alquiler_completo(self):
        # 1. Crear alquiler
        alquiler = Alquiler.objects.create(
            cliente=self.cliente,
            pelicula=self.pelicula
        )
        self.assertFalse(alquiler.pagado)
        self.assertEqual(alquiler.precio, 10.00)
        self.assertIsNone(alquiler.fecha_pago)

        # 2. Marcar como pagado (Pagar)
        alquiler.marcar_pagado()
        
        # 3. Verificar que es una "venta" (Alquiler pagado)
        alquiler.refresh_from_db()
        self.assertTrue(alquiler.pagado)
        self.assertIsNotNone(alquiler.fecha_pago)
        self.assertIsNotNone(alquiler.fecha_devolucion)

    def test_validacion_titulo_pelicula(self):
        # Reto #22: Validar que el título no sea vacío tras strip()
        from django.core.exceptions import ValidationError
        p = Pelicula(titulo="   ", anio=2024, categoria=self.categoria, precio_alquiler=5)
        with self.assertRaises(ValidationError):
            p.full_clean()

    def test_historial_precios(self):
        # Reto #77: Historial de cambios de precio
        self.pelicula.precio_alquiler = 15.00
        self.pelicula.save()
        
        historial = self.pelicula.historial_precios.all()
        self.assertEqual(historial.count(), 2) # El inicial + el cambio
        self.assertEqual(historial.first().precio, 15.00)
