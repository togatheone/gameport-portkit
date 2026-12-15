# Método de progreso de PortKit, versión 1

## Antes de implementar: lista de preparación

Ejecuta `portkit start <directorio> --name "..."` antes de programar para registrar las plataformas de origen y destino, el enfoque y una primera lista de verificación. Pregunta por el alcance, la documentación de autorización de los materiales de origen, el control de versiones y la copia de seguridad, las herramientas de destino, la vía de validación y la información de referencia. Las respuestas son `yes`, `no`, `unknown` o, cuando corresponda, `not_applicable`, con una nota opcional de evidencia. Un `no` en un elemento bloqueante produce `HOLD`; los elementos desconocidos siguen pendientes. Es una autoevaluación, no asesoramiento legal, certificación técnica ni porcentaje de entrega. Actualízala con `portkit readiness report`.

El registro del proyecto conserva riesgos, decisiones y cambios de alcance fechados. PortKit no modifica los pesos al registrar un cambio; actualiza el manifiesto deliberadamente y conserva el historial. La matriz relaciona pruebas con IDs de requisitos y mecánicas, registra cada ejecución y muestra el resultado más reciente por prueba/configuración sin borrar ejecuciones anteriores. No constituye otra medida de finalización.

## 1. Fija el alcance antes de puntuar

Define los requisitos antes de implementar de forma sustancial. Incluye el trabajo de plataforma/motor, ciclo jugable, contenido, controles, renderizado, audio, guardado y validación de lanzamiento que formen parte de la primera entrega. Cada requisito necesita:

- ID estable, título breve y área;
- peso de importancia; la suma debe ser 100;
- criterios de aceptación observables;
- estado y registros de evidencia;
- indicador `gate` si bloquea un hito de lanzamiento.

Modifica los pesos solo junto con una revisión de alcance fechada. Registra lo que se elimina; no reduzcas silenciosamente el denominador para aumentar el porcentaje. Divide requisitos que mezclen resultados independientes.

## 2. Estima el estado de implementación

| Estado | Coeficiente | Significado |
|---|---:|---|
| planned | 0,00 | No se empezó a implementar |
| in_progress | 0,25 | Hay trabajo iniciado; no se demostró la finalización |
| implemented | 0,60 | La implementación existe en una build o artefacto |
| verified | 0,85 | El comportamiento de aceptación pasó en un entorno de prueba identificado |
| accepted | 1,00 | Todos los criterios están marcados como cumplidos y hay evidencia vigente al nivel mínimo del gate |

`estimación = suma(peso × coeficiente del estado) / suma de pesos × 100`.

No es una probabilidad de publicación ni significa que el juego sea “60% jugable”. Es una estimación de estado sobre requisitos definidos por el equipo.

## 3. Registra evidencia y su entorno

Cada evidencia requiere tipo, resultado, fecha, referencia y entorno. Las referencias útiles incluyen commit, build, registro de prueba, captura, incidencia o ejecución en hardware. Conserva los resultados `fail` e `inconclusive`; no los borres para mejorar el porcentaje.

| Tipo de evidencia | Profundidad |
|---|---:|
| design_review | 0,15 |
| source_reference | 0,25 |
| build | 0,35 |
| automated_test | 0,55 |
| emulator_test | 0,75 |
| device_test | 0,90 |
| release_acceptance | 1,00 |

La cobertura y profundidad se informan por separado del estado de implementación. Un emulador no equivale a un dispositivo; validar el arranque no valida una misión. Por defecto, la evidencia con más de 90 días deja de contar como vigente, pero permanece en el historial.

La matriz separa los resultados por plataforma, dispositivo, control, resolución e idioma. Una ejecución más reciente sustituye a la anterior de esa configuración en el resumen; se conservan todas las ejecuciones.

## 4. Trata los gates como bloqueos de publicación

Un gate solo pasa si el estado es `accepted`, todos los criterios están cumplidos y existe evidencia aprobada y vigente que alcance el nivel mínimo indicado. Todos los gates deben pasar antes de que el informe indique que el lanzamiento está listo. Si no hay gates, PortKit lo indica; no deduce preparación a partir de un promedio alto.

Un hito de primera versión jugable puede exigir arranque, entrada a una misión por el flujo normal, control de personaje, completar un objetivo sin reemplazarlo por un script, pantallas de victoria/derrota y guardar/restaurar. Una campaña completa debería añadir gates para todas las misiones y mecánicas críticas del alcance.

## 5. Revisa la incertidumbre en cada hito

1. Compara cada estado con los criterios de aceptación y la evidencia.
2. Registra fallos y resultados no concluyentes; crea tareas de seguimiento.
3. Repite verificaciones antiguas o de alto riesgo en la plataforma destino.
4. Revisa el alcance fijado y registra los cambios con su justificación.
5. Presenta todas las medidas y gates pendientes, no solo el porcentaje principal.

Si los pesos o criterios son subjetivos, el equipo puede comunicar un rango aproximado, por ejemplo ±5–10 puntos porcentuales. PortKit no inventa un intervalo estadístico: sus datos son una descomposición de trabajo escrita por personas, no una muestra aleatoria.

## Límites conocidos

- La herramienta no puede determinar si la lista de requisitos está completa ni si los pesos son justos.
- Un estado demasiado amplio o poco honesto puede producir una estimación engañosa; la evidencia y los gates solo lo hacen más visible.
- La profundidad indica el nivel de validación declarado, no una medida universal de calidad.
- Inventariar assets y catalogar mecánicas no demuestra derechos, compatibilidad ni calidad perceptual.
- Calcular hashes de archivos grandes puede tardar.
