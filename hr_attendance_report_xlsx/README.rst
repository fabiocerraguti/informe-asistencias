===================================
Informe de asistencias a Excel
===================================

Asistente que exporta a Excel un informe de asistencias por empleado:
horas trabajadas, horas teóricas según el horario, ausencias e incidencias.

Uso
===

#. Ir a **Asistencias → Informe Excel de Asistencias**.
#. Elegir el periodo: semana, mes, año o fechas personalizadas.
#. Elegir los empleados (si se deja vacío, se incluyen todos).
#. Marcar **Detalle de fichajes** si se quiere la hoja con cada fichaje.
#. Pulsar **Exportar Excel**.

Hojas del Excel
===============

* **Info**: filtros aplicados, enlaces a las hojas, cómo se calcula y leyenda de colores.
* **Resumen**: totales por empleado, agrupados por departamento.
* **Semanal**: detalle por empleado y semana (de lunes a domingo).
* **Mensual**: detalle por empleado y mes. Solo aparece si el periodo abarca más de un mes.
* **Ausencias**: ausencias del periodo, aprobadas y pendientes.
* **Incidencias**: fichajes sin salida, ausencias pendientes de aprobar y días sin fichar y días con más 1 h de exceso sobre el horario.
* **Fichajes**: cada entrada y salida. Solo aparece si se marca *Detalle de fichajes*.

Cómo se calcula
===============

* **Real**: horas fichadas. Odoo descuenta la pausa de la comida si el fichaje la incluye.
* **Teórico**: horas que el empleado debía trabajar según su horario, sin contar
  festivos ni ausencias aprobadas.
* **Ausencias**: horas de ausencias aprobadas. Las pendientes no se descuentan.
* **Validación**: Real − Teórico.

No se cuentan los días anteriores a la fecha de alta del empleado, que se toma como
la fecha más antigua entre su creación en Odoo y su primer fichaje.

Configuración
=============

El teórico sale del horario asignado a cada empleado
(ficha del empleado → *Información de trabajo* → *Horas laborables*):

* Cada empleado puede tener su propio horario (20 h, 40 h…), con distintas horas cada día.
  Los días sin horas en el horario no cuentan como laborables.
* Para la jornada intensiva de verano, se añaden al horario líneas con
  *Fecha de inicio* y *Fecha de finalización* (visibles en modo desarrollador).
* Los festivos se configuran como ausencias públicas del horario.

Limitaciones conocidas
======================

* Odoo solo guarda el horario actual del empleado. Si se le cambia, los periodos
  anteriores también se calculan con el horario nuevo.
* La columna *Horas extra* de la hoja Fichajes es el dato que guarda Odoo al fichar,
  calculado con el horario de ese momento.

Pruebas
=======

Los tests están en ``tests/`` y comprueban las fechas de los periodos, la validación
de fechas, los cálculos (teórico, real, ausencias, festivos, fecha de alta, horarios
de 20 h) y las incidencias.
