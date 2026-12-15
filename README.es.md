# PortKit

**Idiomas:** [English (US)](README.md) · [Português (Brasil)](README.pt-BR.md) · [Español](README.es.md)

PortKit es un conjunto pequeño, sin dependencias externas en tiempo de ejecución, para equipos que portan o remasterizan juegos. Organiza el progreso con evidencia, inventaría y compara assets, cataloga mecánicas y registra la planificación y las pruebas.

El porcentaje no se deduce de líneas de código, commits ni horas. El equipo define el alcance, los pesos y los criterios observables; PortKit presenta por separado una estimación de implementación, la cobertura y profundidad de la evidencia, y los bloqueos de lanzamiento. Puede usarse junto con flujos de trabajo de programación asistida por IA; no se conecta a un asistente ni envía telemetría.

## Instalación e inicio

Requiere Python 3.11 o posterior. En PowerShell, desde esta carpeta:

```powershell
python -m pip install -e .
portkit --language es start "D:\Proyectos\MiPort" --name "Mi port" --approach native --source-platform PC --target-platform Switch
```

En un terminal interactivo, `start` primero permite elegir Switch o PS Vita como plataforma destino y luego pregunta por la preparación. También puedes indicar el destino con `--target-platform`. El comando crea archivos bajo `.portkit`: checklist inicial, manifiesto de progreso, catálogo de mecánicas, registro del proyecto y matriz de pruebas. Las plantillas iniciales no representan progreso medido; ajusta requisitos y pesos al primer hito real.

Si el proyecto ya tiene `.portkit`, usa `portkit --language es extend "D:\Proyectos\MiPort"`. Solo agrega archivos que falten y conserva los manifiestos existentes. Para usar el módulo sin instalar el comando, ejecuta `python -m portkit --language es ...`.

Idiomas de informes y archivos iniciales: `en-US` (predeterminado), `pt-BR` y `es`. Elige uno con `--language` antes del subcomando o define `PORTKIT_LANGUAGE`. Los nombres de comandos, campos JSON e identificadores de estado permanecen en inglés para que los datos sean compatibles entre equipos e idiomas.

En el asistente interactivo, responde `y` (sí), `n` (no), `u` (desconocido) o `a` (no aplica). La ayuda de terminal y algunos mensajes técnicos de validación permanecen en inglés; los informes, las preguntas de preparación y los archivos de inicio se generan en el idioma elegido.

## Progreso con evidencia

```powershell
portkit --language es progress validate .portkit/progress.json
portkit --language es progress report .portkit/progress.json --output .portkit/progress.md
```

El informe separa la estimación de implementación, la cobertura de evidencia aprobada y vigente, la profundidad de verificación y los criterios bloqueantes. Los pesos deben sumar 100. Cada evidencia incluye tipo, resultado, fecha, referencia y alcance. Un fallo más reciente sustituye un aprobado anterior del mismo tipo y alcance. Consulta [METHODOLOGY.es.md](METHODOLOGY.es.md) para conocer la fórmula y sus límites.

## Riesgos, decisiones y cambios de alcance

`.portkit/planning.json` mantiene un registro fechado. Los cambios se documentan, pero no modifican automáticamente los requisitos ni sus pesos:

```powershell
portkit --language es planning risk-add .portkit/planning.json --id RISK-01 --title "Formato de mapa desconocido" --likelihood high --impact high --mitigation "Inspeccionar los archivos"
portkit --language es planning decision-add .portkit/planning.json --id ADR-01 --title "Renderizador" --decision "Mantener 2D" --rationale "Conserva los sprites"
portkit --language es planning scope-add .portkit/planning.json --id SCOPE-01 --change-type reweight --requirement-id presentation --description "Priorizar el zoom" --rationale "Mejora la lectura en portátil" --weight-before 20 --weight-after 25
portkit --language es planning report .portkit/planning.json --output .portkit/planning.md
```

Al cambiar pesos, registra cada requisito afectado y actualiza el manifiesto manteniendo el total en 100.

## Matriz de pruebas

Define una prueba una vez y registra ejecuciones en distintas plataformas, dispositivos, controles, resoluciones, idiomas y builds. El informe muestra el último resultado por configuración y conserva el historial:

```powershell
portkit --language es matrix add .portkit/test-matrix.json --id touch-select --title "Seleccionar unidad con toque" --category controls --priority high --step "Abrir una misión" --step "Tocar una unidad" --expected "La unidad queda seleccionada" --requirement core-loop --mechanic unit-selection
portkit --language es matrix record .portkit/test-matrix.json --test touch-select --platform Switch --device "Switch portátil" --build 0.1.0 --controller touchscreen --resolution 1280x720 --locale es --result pass --evidence "captures/touch-select.mp4"
portkit --language es matrix validate .portkit/test-matrix.json --progress .portkit/progress.json --mechanics .portkit/mechanics.json
portkit --language es matrix report .portkit/test-matrix.json --output .portkit/test-matrix.md
```

Los IDs del ejemplo deben existir en los archivos correspondientes. Para enlazar una mecánica con las pruebas, agrega los mismos IDs en `test_ids` dentro de `.portkit/mechanics.json` y valida con `portkit --language es mechanics validate .portkit/mechanics.json --matrix .portkit/test-matrix.json`. La matriz no es un porcentaje de finalización.

## Catálogo de mecánicas

```powershell
portkit --language es mechanics validate .portkit/mechanics.json
portkit --language es mechanics report .portkit/mechanics.json --output .portkit/mechanics.md --mermaid .portkit/mechanics.mmd
```

Registra activación, reglas, entradas, salidas, feedback, dependencias, fuentes y IDs de prueba. El catálogo describe lo observado; no descubre automáticamente todas las reglas del ejecutable.

## Inventario de assets

```powershell
portkit assets scan "D:\Assets\originales" --output antes.json --hash
portkit assets scan "D:\Assets\procesados" --output despues.json --hash
portkit --language es assets compare antes.json despues.json --output diferencias.md
```

Registra rutas, extensiones y tamaños; reconoce dimensiones de PNG, BMP y GIF, propiedades básicas de WAV y hashes SHA-256 opcionales. El análisis es de solo lectura; no convierte ni modifica assets.

## Compartir informes en GitHub

`publish` usa el GitHub CLI oficial `gh` para crear un Gist; primero hay que instalarlo y autenticarse. Revisa el informe antes de enviarlo:

```powershell
portkit --language es publish .portkit/progress.json --confirm-upload
```

Por defecto crea un Gist secreto y no listado, pero no privado: cualquiera con el enlace puede verlo. `--public` requiere confirmación adicional. No se publica nada al generar un informe.

## Alcance y licencia

PortKit facilita el seguimiento, pero no puede demostrar que el alcance esté completo ni que los pesos sean justos. Los ejemplos son ficticios y no incluyen datos de juegos comerciales. El código de PortKit usa la licencia MIT; esta no concede derechos sobre juegos ni assets catalogados por sus usuarios.
