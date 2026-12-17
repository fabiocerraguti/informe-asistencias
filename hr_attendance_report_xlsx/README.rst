===================================
Informe de asistencias a Excel
===================================

Asistente que exporta a Excel un informe de asistencias por empleado:
horas trabajadas, horas teóricas según el horario, ausencias e incidencias.

Uso
===

#. Ir a **Asistencias → Informe Excel de Asistencias**.
#. Elegir el periodo: semana, mes, año o fechas personalizadas.
#. Elegir los empleados (si se deja vacío, se incluyen todos los que puede ver el usuario).
#. Marcar **Detalle de fichajes** si se quiere la hoja con cada fichaje.
#. Pulsar **Exportar Excel**.

Hojas del Excel
===============

* **Info**: filtros aplicados, enlaces a las hojas, cómo se calcula y leyenda de colores.
* **Resumen**: totales por empleado, agrupados por departamento.
* **Semanal**: detalle por empleado y semana (de lunes a domingo).
* **Mensual**: detalle por empleado y mes. Solo aparece si el periodo abarca más de un mes.
* **Ausencias**: ausencias del periodo, aprobadas y pendientes.
* **Teletrabajo**: días de teletrabajo del periodo, aprobados y solicitados.
  No aparecen los rechazados ni los borradores.
* **Incidencias**: fichajes sin salida, ausencias pendientes de aprobar, días sin fichar
  y días con más de 1 h de exceso sobre el horario.
* **Fichajes**: cada entrada y salida. Solo aparece si se marca *Detalle de fichajes*.
  La columna *Teletrabajo* indica si ese día el empleado tenía teletrabajo aprobado.

Cómo se calcula
===============

* **Real**: horas fichadas. Odoo descuenta la pausa de la comida si el fichaje la incluye.
* **Teórico**: horas que el empleado debía trabajar según su horario, sin contar
  festivos ni ausencias aprobadas.
* **Ausencias**: horas de ausencias aprobadas. Las pendientes no se descuentan.
* **Validación**: Real − Teórico.

No se cuentan los días anteriores a la fecha de alta del empleado, que se toma como
la fecha más antigua entre su creación en Odoo y su primer fichaje.

Permisos
========

Cualquier usuario interno puede sacar el informe, pero cada uno ve solo a los empleados
que le corresponden según su rol en Asistencias:

* **Administrador de Asistencias**: todos los empleados.
* **Responsable**: él mismo y los empleados que le tienen como aprobador de
  *Asistencia* en su ficha (*Información de trabajo → Aprobadores*).
* **Resto de usuarios**: solo él mismo.

El desplegable de empleados del formulario solo ofrece a los empleados permitidos.
Los datos (fichajes, ausencias…) se leen respetando los permisos que cada usuario
tiene en Odoo.

Configuración
=============

Horarios
--------

El teórico sale del horario asignado a cada empleado
(ficha del empleado → *Información de trabajo* → *Horas laborables*):

* Cada empleado puede tener su propio horario (20 h, 40 h…), con distintas horas cada día.
  Los días sin horas en el horario no cuentan como laborables.
* Los festivos se configuran como ausencias públicas del horario.


Jornada intensiva de verano
---------------------------

Al instalar el módulo se crea un horario *Intensivo*, de lunes a viernes de 8:00 a 15:00.
Para usarlo:

#. Abrir el horario normal (*Empleados → Configuración → Horarios de trabajo*).
#. En el bloque **Jornada de verano**, elegir *Intensivo* en **Horario de verano**.
#. Revisar las fechas (por defecto, del 1 de julio al 31 de agosto).

Las fechas no llevan año, así que se aplica automáticamente todos los años. Cada horario
puede tener su propio horario de verano, o ninguno. El cambio afecta a todos los cálculos
de Odoo que usan ese horario, no solo al informe.

Teletrabajo
-----------

Los días de teletrabajo se leen del calendario de teletrabajo del módulo
``berpia_wfh``. Ese calendario ya incluye los días fijos de cada empleado,
los cambios de día y los días extra solicitados.

El módulo ``berpia_wfh`` es opcional. Si está instalado, el Excel incluye la
hoja *Teletrabajo* y la columna *Teletrabajo* en *Fichajes*. Si no lo está,
el informe funciona igual, sin esa hoja ni esa columna.

El informe solo lee esos datos y respeta las reglas de acceso de ``berpia_wfh``.
Por eso, además de los permisos del propio informe, cada usuario necesita lo
siguiente para ver el teletrabajo:

* **Empleado**: ve su propio teletrabajo. No necesita nada más.
* **Responsable**: ve el teletrabajo de los empleados en cuya ficha figura
  como **Gerente** (*Empleados → ficha del empleado → Gerente*). El campo
  *Mentor* no cuenta, y tampoco ser aprobador de *Asistencia*. Si el Gerente y
  el aprobador de *Asistencia* no son la misma persona, el responsable verá los
  fichajes del empleado pero no su teletrabajo, y en *Fichajes* la columna
  *Teletrabajo* saldrá como *No*.
* **Administrador**: para ver el teletrabajo de todos necesita el grupo
  **Administrador** de *Teletrabajo*, en *Ajustes → Usuarios → usuario →
  Permisos de acceso → Teletrabajo*. No basta con poner el rol *admin* en la
  pestaña *Teletrabajo-Wavext* del usuario: ese campo no da el grupo.

Casos especiales
================

* **Fichaje de hoy sin salida**: no cuenta como *Fichaje sin salida*, porque el
  empleado puede seguir trabajando. Si sigue sin salida al día siguiente, sí sale.
* **Empleados archivados**: salen si tienen fichajes dentro del periodo. Su
  teórico y sus días sin fichar se cuentan hasta su *fecha de baja*.
* **Ausencias que empiezan antes o acaban después del periodo**: en la hoja
  Ausencias, *Días (total)* y *Horas (total)* son los de la ausencia completa. El
  Resumen solo cuenta la parte que cae dentro del periodo.
* **Zona horaria**: las horas se calculan con la zona horaria del usuario; si no
  tiene, con la del horario de la empresa.
* **Semanas en el cambio de año**: las columnas *Año* y *Semana* siguen la
  numeración ISO. Por ejemplo, en el informe de 2025 la última fila sale como
  *Año 2026, Semana 1*, porque esa semana (29/12 a 4/1) tiene más días en 2026.
  Los datos de esa fila solo cuentan del 29/12 al 31/12, como indican *Desde*
  y *Hasta*.

Limitaciones conocidas
======================

* Odoo solo guarda el horario actual del empleado. Si se le cambia, los periodos
  anteriores también se calculan con el horario nuevo.
* La columna *Horas extra* de la hoja Fichajes es el dato que guarda Odoo al fichar,
  calculado con el horario de ese momento.
* Los empleados sin horario asignado no salen en el informe.
* Si un empleado se archiva sin *fecha de baja*, su teórico se cuenta para el
  periodo entero.
* El responsable solo ve las ausencias de los empleados de los que es aprobador
  de *Ausencias*, por las reglas de acceso de Odoo.

Pruebas
=======

Los tests están en ``tests/`` y comprueban:

* **Periodos y fechas**: meses, año, cuándo sale la hoja Mensual y validación de fechas.
* **Cálculos**: teórico, real, ausencias, festivos, fecha de alta, horario de 20 h,
  jornada de verano (también la columna *Jornada*), semanas que empiezan a mitad,
  suma del Resumen y meses.
* **Exportación**: un periodo de varios meses genera el Excel completo con todas las
  hojas.
* **Incidencias**: los cuatro tipos, los casos en que no deben salir, el fichaje
  en curso de hoy y los días posteriores a la fecha de baja.
* **Permisos**: qué empleados y qué ausencias ve cada tipo de usuario, que un
  empleado no permitido pasado a mano se descarta, los empleados archivados y la
  zona horaria por defecto.
* **Teletrabajo**: qué estados salen en la hoja, la columna de Fichajes y que cada
  empleado ve solo lo suyo. Estos tests se saltan si ``berpia_wfh`` no está
  instalado.
