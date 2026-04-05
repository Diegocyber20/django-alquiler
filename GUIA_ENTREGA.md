# Guía de Mantenimiento y Entrega Final
**Alumno:** Diego Canaquiri Panduro | **Token:** 3E850C91A44B

## 1. Procedimiento de Lanzamiento (Reto #98)
1. Activar entorno virtual: `.venv\Scripts\activate`.
2. Aplicar migraciones: `python manage.py migrate`.
3. Cargar datos base: `python manage.py seed_data`.
4. Verificar integridad: `python manage.py check`.
5. Iniciar servidor: `python manage.py runserver`.

## 2. Plan de Recuperación (Rollback) (Reto #99)
En caso de error crítico en la base de datos:
1. Detener el servidor.
2. Localizar el último backup en la carpeta `/backups/`.
3. Reemplazar el archivo `db.sqlite3` actual con la copia del backup.
4. Reiniciar el servidor.

## 3. Checklist Final de Calidad (Reto #100)
- [x] Los 100 retos implementados o verificados.
- [x] Parámetros de negocio personalizados aplicados (Stock: 4, Mora: S/4, Slug: diego--47).
- [x] Migraciones al día.
- [x] Tests pasando satisfactoriamente.
- [x] Variables de entorno configuradas en `.env`.
- [x] Panel admin profesional con inlines y autocompletado.
- [x] Borrado lógico funcionando en Categorías, Películas y Clientes.
