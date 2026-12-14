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

La pantalla muestra un marcador circular **VP**. Solo suma una detección cuando
la ronda intencional termina confirmada como verdadero positivo; activaciones
en descansos, detecciones previas al marcador, intentos excluidos y el
entrenamiento no aumentan el marcador. En los descansos aparece una mascota
sencilla con un recordatorio para respirar.

Cada participante guarda su calibración en un JSON independiente dentro de
`data/profiles/`. El botón **Borrar datos** pide confirmación y vacía
únicamente el JSON del participante seleccionado, conservando el archivo; el
CSV, los respaldos y las calibraciones de otros participantes permanecen
intactos. Después de vaciarlo, es necesario calibrarse otra vez antes de iniciar
una prueba.
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,1,intento,TP,1,3391,7453
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,2,descanso,TN,0,,5046
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,3,intento,TP,1,1891,8641
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,4,descanso,TN,0,,5016
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,5,intento,TP,1,2453,6093
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,6,descanso,TN,0,,5047
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,7,intento,TP,1,1657,7141
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,8,descanso,TN,0,,5031
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,9,intento,TP,1,2485,7250
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,10,descanso,TN,0,,5000
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,11,intento,TP,1,1203,7266
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,12,descanso,TN,0,,5047
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,13,intento,TP,1,1453,6922
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,14,descanso,TN,0,,5016
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,15,intento,TP,1,2656,6500
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,16,descanso,TN,0,,5031
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,17,intento,TP,1,1531,6860
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,18,descanso,TN,0,,5031
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,19,intento,TP,1,1656,7735
0,No,5a1cf8d4-307a-44ed-8c19-3059a18b42eb,20,descanso,TN,0,,5063
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,1,intento,TP,2,359,6640
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,2,descanso,TN,0,,5015
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,3,intento,TP,1,3735,6813
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,4,descanso,FP,1,,5000
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,5,intento,TP,1,844,6328
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,6,descanso,TN,0,,5000
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,7,intento,TP,1,3578,5765
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,8,descanso,TN,0,,5047
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,9,intento,TP,1,2250,6203
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,10,descanso,TN,0,,5031
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,11,intento,TP,1,2468,5875
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,12,descanso,TN,0,,5000
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,13,intento,TP,1,3297,6157
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,14,descanso,TN,0,,5000
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,15,intento,TP,1,2875,5672
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,16,descanso,TN,0,,5032
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,17,intento,TP,1,4688,5593
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,18,descanso,TN,0,,5046
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,19,intento,TP,1,2250,5969
1,No,e525a430-8da3-466d-b849-2fe6df4c09aa,20,descanso,TN,0,,5016
