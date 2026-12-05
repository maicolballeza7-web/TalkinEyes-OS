# TalkinEyes Experimental Benchmark

Desde la raíz del proyecto, ejecuta:

```powershell
.\.venv\Scripts\python.exe -m experimental.main_experimental
```

Introduce el número del participante y pulsa **Iniciar calibración**. Al
terminar, puedes practicar con **Entrenamiento** o iniciar la prueba. Cada
sesión alterna diez rondas intencionales y diez de descanso. Los parpadeos solo
se cuentan si pasan el motor, la confianza y el cooldown originales; el
benchmark no activa voz, menús ni alertas.

En cada ronda intencional, el facilitador pulsa **F8** o **Espacio** para
marcar el inicio del intento. Solo se cuenta una detección válida dentro de los
siguientes ocho segundos. Si no se marca el intento, se clasifica como
`EXCLUIDA`, no como `FN`. Durante los descansos de cinco segundos, solo se
acumulan las activaciones que llegan a la capa de selección. **F9** inicia el
entrenamiento cuando está visible el menú de actividades.

El entrenamiento dura como máximo diez segundos, usa una instancia aislada del
motor con los umbrales calibrados y no se registra en el CSV. Si no detecta un
parpadeo, puedes reintentarlo o volver al menú.

Cada ronda se añade inmediatamente a `data/pilot_results.csv`. El archivo usa
las columnas `participante,usa_lentes,sesion,prueba,fase,resultado,activaciones,
tiempo_respuesta_ms,duracion_ms`. El dato de lentes se selecciona antes de
calibrar y se adjunta a cada fila. Las métricas se calculan al terminar la
sesión; los casos no clasificables se muestran como `N/D`. Si se encuentra un
esquema CSV histórico compatible, se migra conservando el archivo previo en
una copia `pilot_results_legacy_backup_<fecha>.csv`. El archivo local se ignora
en Git para no publicar datos de participantes. El programa no guarda video.

La pantalla de prueba y entrenamiento usa un marcador circular **SCORE**. En
la sesión suma las selecciones que superaron los filtros existentes; en
entrenamiento lleva un conteo visual separado que no se incorpora al CSV. En
los descansos aparece una mascota sencilla con un recordatorio para respirar.

Cada participante guarda su calibración en un JSON independiente dentro de
`data/profiles/`. El botón **Borrar datos** pide confirmación y vacía
únicamente el JSON del participante seleccionado, conservando el archivo; el
CSV, los respaldos y las calibraciones de otros participantes permanecen
intactos. Después de vaciarlo, es necesario calibrarse otra vez antes de iniciar
una prueba.
