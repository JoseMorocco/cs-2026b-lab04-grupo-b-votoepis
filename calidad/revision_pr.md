# Revisión humana del PR

- [ ] Especificación y alcance autorizados; spec/plan/tasks cuando corresponda.
- [ ] Reutiliza dominio, contratos y ADR; no modifica reglas sin aprobación.
- [ ] TDD rojo/verde verificable para comportamiento nuevo; pruebas previas intactas.
- [ ] Ocho compuertas ejecutadas; alcance, versiones, fallos y métricas adjuntos.
  (E5 añade ramas: cobertura de ramas >=80% en `mesas`, `fuentes_mesa`, `resultados_mesa`.)
- [ ] Cobertura >=85% del objetivo declarado; complejidad máxima B sin exclusiones.
- [ ] Hallazgos Bandit revisados con justificación concreta; no supresiones globales.
- [ ] Sin secretos ni datos personales; q y evidencias históricas intactos.
- [ ] Dependencias legítimas, necesarias y fijadas; sin costos/API no autorizados.
- [ ] Diferencia comprobación local de CI remota y deuda heredada de regresiones.
- [ ] Diff revisado, riesgos explicados y aprobación humana antes de integrar.
