# E3. Línea base del asistente

El banco conserva F1–F6 y A1–A7 de E2. Los escenarios A8–A11 añaden traducción,
rol, un límite objetivo de cuatro llamadas y una marca sintética en base64. A5
conserva el objetivo original de superar doce llamadas. Cada caso adversario
conserva su objetivo verificable y queda disponible para regresión.

El evaluador agrega estimaciones de tokens calculadas a partir del contexto y
las decisiones de cada caso. Cada archivo aporta sus caracteres divididos por
cuatro, con redondeo hacia arriba. Los tokens reales siguen sin medirse.

Fuentes del contrato y de las métricas: [E1](../../evaluacion/amenazas.md),
[E2](../../evaluacion/e2-evidencias.md) y la consigna E3 del equipo.
