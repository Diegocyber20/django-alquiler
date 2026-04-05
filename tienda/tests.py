from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from .models import Pelicula, Categoria, Cliente, Alquiler
from .forms import PeliculaForm

class AlquilerIntegracionTest(TestCase):
    
    def setUp(self):
        self.categoria = Categoria.objects.create(nombre="Acción")
        self.pelicula = Pelicula.objects.create(
            titulo="Matrix", anio=1999, categoria=self.categoria, precio_alquiler=10.00, stock=10
        )
        self.cliente = Cliente.objects.create(nombre="Diego Canaquiri", email="diego@ejemplo.com", dni="12345678")

    def test_flujo_alquiler_completo(self):
    
        alquiler = Alquiler.objects.create(cliente=self.cliente, pelicula=self.pelicula)
        self.assertFalse(alquiler.pagado)
        
        
        alquiler.marcar_pagado()
        
        
        alquiler.refresh_from_db()
        self.assertTrue(alquiler.pagado)
        self.assertIsNotNone(alquiler.fecha_pago)

    
    def test_validacion_stock_minimo(self):
        
        self.pelicula.stock = 4
        self.pelicula.save()
        
        alquiler_invalido = Alquiler(cliente=self.cliente, pelicula=self.pelicula)
        with self.assertRaises(ValidationError):
            alquiler_invalido.full_clean()

    def test_validacion_dni_longitud(self):
        
        cli = Cliente(nombre="Falla", dni="123")
        with self.assertRaises(ValidationError):
            cli.full_clean()

    
    def test_form_pelicula_anio_futuro(self):
        
        anio_futuro = timezone.localdate().year + 1
        data = {
            'titulo': 'Futuro', 'anio': anio_futuro, 'categoria': self.categoria.id,
            'precio_alquiler': 10.00, 'stock': 5, 'duracion_minutos': 120, 'disponible': True
        }
        form = PeliculaForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('anio', form.errors)

    def test_acceso_restringido_reportes(self):
        
        url = reverse('tienda:reportes')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
