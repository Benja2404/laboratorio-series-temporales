# Contexto y directrices de desarrollo — Laboratorio virtual

**Proyecto:** Diseño e implementación de un entorno experimental reproducible para la evaluación comparativa de modelos de predicción de series temporales.
**Equipo:** Benjamín Contreras y Felipe Muñoz. **Entrega:** 18/12/2026. **Contexto actualizado:** 08/12/2026.

## 1. Misión y estado actual

Construir un prototipo local en Python y Streamlit que permita cargar series temporales, configurar modelos, ejecutar pronósticos bajo un protocolo común, comparar resultados y reconstruir experimentos. El objetivo académico es validar el entorno, no demostrar la superioridad universal de un modelo. La referencia visual y funcional es MATLAB/START, sin obligación de replicar su interfaz.

El repositorio y sus carpetas base ya existen; el informe tiene aproximadamente 45 % de avance. No se ha inspeccionado aquí el código ni se ha confirmado el estado de los módulos. Antes de modificar archivos, inspecciona el árbol real, README, dependencias, configuración y pruebas existentes. No dupliques componentes ni des por implementadas funcionalidades sin evidencia.

## 2. Marco académico y metodología

Fuente principal: Anteproyecto_BC_FM.pdf, secciones 5, 6, 7 y 10. El proyecto usa investigación aplicada y desarrollo tecnológico cuantitativo y experimental, con desarrollo iterativo e incremental. Cada incremento se diseña, implementa, prueba y valida antes de integrarlo. La planificación operativa de diciembre comprime el calendario original de diez semanas; no cambia los objetivos académicos.

- OE1: analizar literatura, bibliotecas y plataformas para delimitar necesidades y restricciones.
- OE2: especificar requerimientos y procedimientos comunes de datos, particiones, horizontes, métricas y registro.
- OE3: diseñar arquitectura modular y contratos de integración.
- OE4: implementar un prototipo con datos y modelos acotados; fundacionales sujetos a factibilidad.
- OE5: evaluar corrección funcional, consistencia, trazabilidad y reproducibilidad.
- OE6: analizar desempeño predictivo y costo computacional, documentando limitaciones.

## 3. Stack y restricciones

- Python 3.12.10 como versión de referencia; entorno local `.venv`, pip y dependencias fijadas. VS Code, Git, GitHub y SourceGit. Desarrollo en Windows; evitar rutas absolutas y procurar portabilidad a macOS.
- Streamlit para UI; pandas y NumPy para datos; scikit-learn para modelos clásicos; Plotly para gráficos; openpyxl para XLSX; pytest para pruebas y Ruff para calidad. Selección propuesta: instalar solo dependencias utilizadas y verificar compatibilidad real.
- No introducir Docker, servicios externos, GPU obligatoria, autenticación ni infraestructura de producción sin aprobación. No cambiar de framework, gestor de entornos ni arquitectura existente sin justificación y acuerdo.
- MLflow y PyTorch/JAX aparecen en el anteproyecto, pero su uso efectivo queda por confirmar. Registro local como alternativa propuesta para el MVP, sujeto a aprobación académica. No afirmar que ya se integraron.

## 4. Arquitectura lógica propuesta

Adapta estas responsabilidades a las carpetas existentes; no impongas una estructura nueva sin inspección. Mantén la lógica científica independiente de Streamlit.

- **UI:** carga de datos, selección de fecha/objetivo/variables, configuración de experimento, selección de modelos, resultados e historial. Usar formularios y estado de sesión para evitar ejecuciones accidentales al rerenderizar.
- **Datos:** lectores CSV, TXT delimitado y XLSX, validación de esquema y fechas, limpieza explícita, preparación temporal y particiones. Diseñar una interfaz extensible para futuros lectores de base de datos.
- **Modelos:** contrato común, adaptadores independientes y catálogo descubierto desde una carpeta de manifiestos. Eliminar o agregar un modelo confiable debe actualizar el catálogo al recargar, sin editar la UI.
- **Experimentos:** orquestación de configuración, entrenamiento/inferencia, predicciones alineadas, manejo de errores y medición de tiempos.
- **Evaluación:** métricas puras, comparabilidad y visualizaciones a partir de resultados, no de cálculos duplicados en UI.
- **Persistencia:** guardar configuraciones, identidad de datos, versiones, predicciones y métricas; recuperar y repetir ejecuciones.
- **Pruebas y documentación:** fixtures pequeños, pruebas unitarias e integración de punta a punta; README de instalación, uso y extensión.

## 5. Contratos y parametrización

Propuesta a confirmar con el equipo antes de codificar: cada manifiesto JSON declara identificador único, nombre, adaptador registrado, capacidades (variables exógenas, multivariado, entrenamiento o inferencia), restricciones y parámetros tipados con valores por defecto, rangos y opciones. La UI genera controles a partir del esquema y valida valores antes de ejecutar. La cantidad de neuronas solo aparece si el modelo admite ese parámetro. No cargar código arbitrario desde archivos subidos por usuarios; solo adaptadores confiables del repositorio. Manejar manifiestos inválidos o dependencias ausentes con errores explícitos y sin inutilizar todo el catálogo.

Contrato conceptual: `fit` cuando corresponda, `predict` para horizonte definido, entrada con contexto disponible al origen y salida con fechas/valores alineados. Los adaptadores preentrenados pueden omitir entrenamiento si el contrato lo declara. Separar configuración del modelo, configuración del experimento y resultado. Definir tipos y estructuras concretas tras inspeccionar el repositorio; no asumir que estas interfaces ya existen.

## 6. Reglas científicas obligatorias

- Ordenar cronológicamente y definir política explícita para duplicados, faltantes, frecuencia irregular y formatos inválidos. No corregir datos silenciosamente.
- Separar entrenamiento y prueba por tiempo; no usar partición aleatoria. Si hay ajuste de hiperparámetros, usar validación temporal dentro del entrenamiento, nunca el conjunto de prueba.
- Ajustar escaladores, imputadores y demás transformaciones aprendidas exclusivamente con entrenamiento. Construir rezagos sin utilizar información futura; las variables exógenas futuras solo pueden usarse si realmente están disponibles al origen del pronóstico.
- Comparar modelos con el mismo dataset, objetivo, origen, horizonte y observaciones evaluadas; registrar incompatibilidades. No comparar directamente métricas de objetivos o escalas diferentes.
- MAE = promedio de errores absolutos; RMSE = raíz del promedio de errores cuadrados. Verificar con ejemplos calculables a mano y rechazar desalineación o valores no finitos. Calcular sobre la escala original del objetivo cuando aplique.
- Registrar tiempos de entrenamiento e inferencia de manera consistente (si aplica), versiones, hardware relevante y condiciones de ejecución. No inventar benchmarks.
- Reproducibilidad: guardar configuración completa, semilla si aplica, identificador/hash del dataset, referencia al archivo original, versión de código y bibliotecas, corte temporal, horizonte, parámetros, predicciones y métricas. No prometer igualdad exacta entre hardware distinto: definir tolerancias y reportar diferencias. No almacenar secretos ni datos privados innecesarios.

## 7. Alcance y prioridades

MVP obligatorio propuesto: carga CSV/TXT/XLSX; selección de columnas y horizonte; preprocesamiento y split temporal; adaptadores y catálogo dinámico; dos modelos base; formularios de parámetros; ejecución comparativa; MAE/RMSE; gráfico real vs pronóstico; tabla y exportación; registro y repetición; pruebas y documentación.

Modelos iniciales propuestos (no definitivos del anteproyecto): Naive y autorregresión lineal. Validar factibilidad y elección antes de implementarlos. TimesFM y Kronos son candidatos condicionados a hardware, dependencias, licencia y datos compatibles; Kronos requiere datos financieros apropiados. No bloquear el MVP por ellos. Documentar decisiones de exclusión. Bases de datos, MLflow y búsqueda automática de hiperparámetros quedan fuera de ruta crítica salvo acuerdo expreso. No presentar funciones pospuestas como realizadas.

## 8. Plan operativo y entregables

Capacidad asumida: 20 h por integrante en cada una de las dos semanas calendario del 9 al 13 y del 14 al 18 de diciembre; 80 horas-persona en total. Plan de 60 h y reserva de 20 h. Incluye sábado 12 y domingo 13. Las estimaciones son preliminares y no incluyen una estimación independiente del 55 % restante del informe. No asignar responsables automáticamente.

### T01 - Cerrar alcance MVP y contrato experimental

Fecha límite: 2026-12-09 | 2 h-persona.

Objetivo: OE2/OE3  
Dependencias: Ninguna  
Criterio de aceptación: Documento breve con modelos, dataset, horizonte, split, métricas y decisión de alcance; verificar disponibilidad de dependencias.

### T02 - Configurar entorno y esqueleto Streamlit

Fecha límite: 2026-12-09 | 2 h-persona.

Objetivo: OE4  
Dependencias: Ninguna  
Criterio de aceptación: Arranque local con Python 3.12, dependencias fijadas, README y .gitignore.

### T03 - Implementar carga y validación de datos

Fecha límite: 2026-12-09 | 4 h-persona.

Objetivo: OE4  
Dependencias: T01  
Criterio de aceptación: CSV, TXT delimitado y XLSX; errores claros para fechas inválidas, duplicados y datos faltantes; prueba con fixtures.

### T04 - Definir contrato y registro dinámico de modelos

Fecha límite: 2026-12-10 | 4 h-persona.

Objetivo: OE3/OE4  
Dependencias: T01  
Criterio de aceptación: Adaptador común y manifiesto JSON validado; agregar o retirar un modelo confiable modifica catálogo al recargar.

### T05 - Implementar split temporal y preparación

Fecha límite: 2026-12-10 | 4 h-persona.

Objetivo: OE4  
Dependencias: T03  
Criterio de aceptación: Selección de columnas, orden temporal, horizonte y split; transformaciones ajustadas solo con entrenamiento; pruebas de fuga.

### T06 - Integrar modelos Naive y autoregresión lineal

Fecha límite: 2026-12-11 | 4 h-persona.

Objetivo: OE4  
Dependencias: T04,T05  
Criterio de aceptación: Dos adaptadores con predicciones alineadas al horizonte; usar solo información disponible al origen; pruebas de salida.

### T07 - Construir UI de datos y configuración dinámica

Fecha límite: 2026-12-11 | 4 h-persona.

Objetivo: OE4  
Dependencias: T02,T03,T04,T05  
Criterio de aceptación: Selección de fecha, objetivo, variables compatibles, horizonte y parámetros declarados; validación de entradas.

### T08 - Implementar motor de ejecución y métricas

Fecha límite: 2026-12-12 | 4 h-persona.

Objetivo: OE4/OE5  
Dependencias: T06  
Criterio de aceptación: Ejecutar modelos sobre mismo corte y horizonte; MAE y RMSE contrastadas con ejemplo manual; medir duración.

### T09 - Registrar y reconstruir experimentos

Fecha límite: 2026-12-12 | 4 h-persona.

Objetivo: OE4/OE5  
Dependencias: T06  
Criterio de aceptación: Guardar configuración, hash del dataset, versión de código y dependencias, semilla, predicciones y métricas; reconstrucción desde configuración y dataset original.

### T10 - Integrar resultados y gráficos en Streamlit

Fecha límite: 2026-12-13 | 4 h-persona.

Objetivo: OE4  
Dependencias: T07,T08,T09  
Criterio de aceptación: Gráfico real vs predicción, tabla de métricas y exportación de resultados; flujo de punta a punta.

### T11 - Ejecutar pruebas funcionales y de integración

Fecha límite: 2026-12-13 | 4 h-persona.

Objetivo: OE5  
Dependencias: T08,T09  
Criterio de aceptación: Pruebas de entrada inválida, split, métricas y registro; pytest sin fallos en alcance acordado.

### T12 - Ejecutar experimentos controlados

Fecha límite: 2026-12-14 | 4 h-persona.

Objetivo: OE5/OE6  
Dependencias: T10,T11  
Criterio de aceptación: Dataset identificado, dos modelos bajo mismo protocolo, resultados y tiempos guardados.

### T13 - Repetir experimentos y validar reproducibilidad

Fecha límite: 2026-12-15 | 4 h-persona.

Objetivo: OE5  
Dependencias: T12  
Criterio de aceptación: Repetición desde configuración y dataset identificado; tolerancia numérica definida y diferencias documentadas.

### T14 - Corregir defectos y documentar instalación

Fecha límite: 2026-12-16 | 4 h-persona.

Objetivo: OE5  
Dependencias: T13  
Criterio de aceptación: Defectos críticos cerrados o documentados; instrucciones para ejecutar y agregar modelo.

### T15 - Consolidar evidencias y resultados del informe

Fecha límite: 2026-12-16 | 4 h-persona.

Objetivo: OE6  
Dependencias: T12  
Criterio de aceptación: Tablas, gráficos, costos, limitaciones y trazabilidad incorporados al informe.

### T16 - Cerrar entrega y preparar demo

Fecha límite: 2026-12-17 | 4 h-persona.

Objetivo: OE6  
Dependencias: T14,T15  
Criterio de aceptación: Versión etiquetada, demo reproducible, revisión final de entregables y respaldo.

Objetivo de integración: flujo completo funcional el 13/12. Validación del 14 al 17/12. El 18/12 queda como reserva y entrega. Si una dependencia se bloquea, informar y priorizar una alternativa mínima verificable; no ampliar el alcance silenciosamente.

## 9. Protocolo de trabajo para el asistente de código

1. Al iniciar una tarea, lee este documento y las instrucciones existentes del repositorio; inspecciona archivos pertinentes, cambios locales y pruebas. Identifica ID de tarea, objetivo, dependencias y criterio de aceptación. Si ya existe código válido, reutilízalo.
2. Propón un plan breve de cambios y realiza incrementos pequeños. No reescribas módulos ajenos a la tarea ni borres trabajo de los integrantes. No instales dependencias nuevas innecesarias ni cambies contratos públicos sin explicar el impacto.
3. Usa Python tipado donde aporte claridad, funciones pequeñas, nombres coherentes con el repositorio, separación de responsabilidades y errores accionables. Evita sobreingeniería. No incrustes datasets, credenciales ni rutas personales en código.
4. Ejecuta las pruebas relevantes y Ruff si está configurado. En Windows, usar el intérprete de `.venv`; comandos de referencia: `py -3.12 -m venv .venv`, `.venv\Scripts\python.exe -m pip install -r requirements.txt`, `.venv\Scripts\python.exe -m pytest`. Para Streamlit, usa el entrypoint real del repositorio con `python -m streamlit run <entrypoint>`. No inventes rutas ni declares resultados no ejecutados.
5. Finaliza indicando archivos modificados, comportamiento implementado, comandos ejecutados, resultados reales, limitaciones y siguiente dependencia. Actualiza documentación cuando corresponda. No hagas commit, push, merge, reset destructivo ni modifiques ramas sin autorización explícita; el equipo gestiona Git mediante SourceGit.
6. Si falta una decisión que afecta el protocolo experimental, el alcance académico, la compatibilidad de un modelo o los datos, presenta alternativas y solicita decisión. Para detalles menores reversibles, sigue convenciones existentes y documenta la suposición.

## 10. Definición de terminado

Una tarea está terminada si cumple su criterio de aceptación, tiene pruebas pertinentes ejecutadas, no introduce regresiones conocidas, deja documentación/evidencia suficiente y está revisada por el equipo. Una ejecución experimental solo es válida si se puede identificar y reconstruir bajo condiciones registradas. No confundir un prototipo que inicia con un entorno experimental validado.

Fuentes internas: anteproyecto BC/FM (objetivos, alcances, metodología, hitos) y planificación operativa del 9 al 18 de diciembre de 2026 con fines de semana. Las decisiones de arquitectura, modelos base y stack complementario aquí descritas son propuestas técnicas, no resultados comprobados ni cambios académicos aprobados.
