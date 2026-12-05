# Revisión de PR — HU-L12-01 (E4)

Revisión sobre **diff local** `git diff BASE..HEAD`; no hay push, PR remoto ni CI remota.
**No se hace pasar a un asistente por integrante humano.** Revisor humano **pendiente**;
no se inventa aprobación. Fecha/revisor se omiten por no estar confirmados.

- BASE real: `d0a22f2cb200068d250cbe011217d9de256f85ab`.
- E3 HEAD al inicio de E4: `1876492a2b4b9a54bcffbbc38fa17d1f05d89421`.
- Diff preservado: `docs/lab12/evidencias/e4-diff.txt`.
- Prompt usado (texto exacto): «Revisa el diff de HU-L12-01. Identifica defectos
  demostrables, riesgos de privacidad, autorización, fuente, concurrencia y regresiones.
  Cita archivo/línea, severidad, prueba y propuesta. No edites todavía».
- Asistente revisor: asistente de IA en **sesión nueva aislada** (sin acceso a solución
  final ni autoaprobación); **no edita**; no declara revisión humana. Salida real:
  `docs/lab12/evidencias/e4-revision-ia.txt`. **No se autoaprueba.**
- Decisiones P1–P6: **pendientes de validación humana** (spec E2; no se declara aprobación).
- **Resultado de pruebas E4 (real):** pruebas específicas **41 passed**; suite general
  **257 passed**; siete compuertas **7/7 APROBADA** (`docs/lab12/evidencias/e4.json`,
  `e4-especifico.log`, `e4-general.log`, `e4-verificar.log`); cobertura **95.73%**.
  **Las 3 pruebas de revisión añadidas pasaron sin requerir modificar lógica**; no se
  finge una corrección funcional. No se silencia ningún fallo; sin xfail; sin umbrales
  bajados; sin nuevas dependencias.
- **CI remota / PR / aprobación humana pendientes.**

## Hallazgos (estructura requerida)

Columnas: **hallazgo IA** · **hallazgo humano** · **coincidencia/falso positivo** ·
**decisión** · **corrección** · **prueba**. Hallazgo humano vacío = sin revisión humana
confirmada (pendiente). Severidad y referencias en `e4-revision-ia.txt`. No se inventan
hallazgos; los "conocidos" del enunciado se marcan como tales.

| # | hallazgo IA | hallazgo humano | coincidencia/falso positivo | decisión | corrección | prueba |
| --- | --- | --- | --- | --- | --- | --- |
| D1 | `_comprobar_conteos` (`fuentes_mesa.py` L55-61, `len(dict(conteos))` L57) propaga `ValueError`/`TypeError` crudo en acta malformada, no `ErrorMesa('DATOS_INCONSISTENTES')`; `Acta` no valida. Severidad Medio. | — | Coincidencia (reproducido). | Registrar; **pendiente decisión humana**; sin cambio funcional E4 (contrato E3 exacto + pruebas mandadas verdes; no inventar corrección). | Propuesta: validar pares `(UUID,int estricto>0)` antes de `dict`; `try/except (ValueError,TypeError,KeyError,AttributeError)`→`DATOS_INCONSISTENTES`. **No aplicada en E4.** | Prueba actual `test_cantidades_no_enteras_en_el_acta` (T1) para cantidad no entera; **no hay prueba para aridad≠2** (hueco). Propuesta: `Acta(...,((A,2,3),(B,1)))`→`ErrorMesa`. |
| D2 | `_comprobar_filas` no valida `isinstance(fila, Fila)`; `desglose` propaga `AttributeError` (`fuentes_mesa.py` L76-83,L85-93). Severidad Medio. | — | Coincidencia. | Registrar; pendiente humano; sin cambio funcional E4. | `try/except (AttributeError,TypeError,ValueError,KeyError)`→`DATOS_INCONSISTENTES`; `isinstance(fila,Fila)`. **No aplicada.** | `test_filas_duplicadas`, `test_candidato_desconocido`, `test_particion_incompleta`, `test_revision_datos_ausentes_y_catalogo_corrupto`; hueco `filas + ('junk',)`. |
| D3 | `FuenteSintetica.desglose` no resuelve mesa ni canonicaliza; `()` ambiguo (desconocida vs registrada sin votos); `resolver` no `codigo_canonico`. Severidad Medio (mitigado por servicio que llama `resolver`). | — | Coincidencia; mitigación real reconocida. | Registrar; pendiente humano; sin cambio funcional E4; no rompe `ServicioMesas`. | `desglose` re-`_comprobar_catalogo`, `codigo_canonico`, `MESA_NO_ENCONTRADA`, `_comprobar_conteos`. **No aplicada.** | `test_mesa_desconocida_resolver_antes_de_desglose`, `test_resolver_mesa_conocida_y_desconocida`, `test_desglose_mesa_vacia_registrada`, `test_s5`, `test_s10`; nota: test actual `raises` hace inalcanzable el `desglose` tras `resolver`. |
| D4 | `PublicacionMesa` `frozen` pero sin `__post_init__`; no valida orden/UUID/entero/`>=0`/`estado`. Severidad Bajo-Medio. | — | Coincidencia. | Registrar; pendiente humano; `ServicioMesas` sólo construye válido; sin cambio E4. | `__post_init__`. **No aplicada.** | `test_s1`, `test_s3_s7`, P4 `contenido`; hueco construcción inválida. |
| D5 | `Catalogo.registrar` check-then-act sin `RLock`; no atómico; `Catalogo` no conectado. Severidad Bajo-Medio. | — | Coincidencia; no reproducido bajo CPython+GIL pero sin garantía. | Registrar; pendiente humano; sin cambio E4. | `RLock` + `with`; integrar `Catalogo`. **No aplicada.** | `test_alias_colision_y_clave_compuesta`, `test_ceros_iniciales_conservados`; hueco concurrencia `Catalogo`. P4 concurrencia cubierta en `ServicioMesas` (`test_s3_s7_alias_repeticion_concurrente`). |
| D6 | Autorización P3/P4 no recibe contenido exacto por mesa; `testigo` crudo pre-verificación; `acta.huella` global; `autorizar` público reasignable; `not self.autorizar(...)` truthiness; `autorizar` lanzando→crudo; `autorizar` dentro de lock. Severidad Medio. | — | Coincidencia; **no se demuestra salida no autorizada**; seguridad sostenida por re-verificación + `_acta`→`autorizar`→`resolver`→`_proyeccion` + P4 atómico + `RLock`. | Registrar; pendiente humano; **canal confiable real pendiente**; sin cambio funcional E4. | `autorizar(e,m,contenido)`, `is True`, `try→APROBACION_REQUERIDA`, snapshot `acta`, testigo verificado, no callback bajo lock. **No aplicada.** | `test_s8_permiso_y_repeticion`, `test_s8...`, `test_s7_conflicto`, `test_s9_acta_y_procedencia`, `test_fuente_ausente_y_eleccion_desconocida`, `test_revision_consulta_no_devuelve_publicacion_obsoleta`; hueco `autorizar` malformado. |
| D7 | `verificar_acta` no envuelto; propaga excepción; `_comprobar_conteos` una vez; `_acta` re-lee `self.acta`; `desglose` re-lee `acta`. Severidad Bajo-Medio. | — | Coincidencia. | Registrar; pendiente humano; sin cambio E4. | `try ok...except→False`, `ok is True`, re-`_comprobar_conteos`. **No aplicada.** | `test_s9_acta_y_procedencia` (`verificar_acta=lambda *_: False`); hueco `verificar_acta` que lanza. Ver D8. |
| D8 | No instantánea coherente; TOCTOU; `_bloqueo` no protege `fuente`; `FuenteSintetica` mutable. Severidad Medio. **Nota técnica conocida re-etiquetada.** | — | Coincidencia con nota del enunciado; no se afirma nueva explotación en CPython; no reproducido con fuente estable. | Registrar; pendiente humano; **no TOCTOU resuelto en producción**. | Producción: fuente inmutable + instantánea coherente + bloqueo compartido + re-validar + persistencia + lock cross-process. **No aplicada.** | `test_s3_s7`, `test_s9`, `test_revision_consulta_no_devuelve_publicacion_obsoleta`, `test_revision_datos_ausentes_y_catalogo_corrupto`, `test_s7_conflicto`; no test hilo mutador. |
| D9 | `_proyeccion` crea `PublicacionMesa(uuid4(),...)` temporal en `consultar`; `contenido()` excluye `id`; no cambia ID almacenado; trabajo innecesario. Severidad Bajo. **Nota conocida.** | — | Coincidencia; no defecto. | Registrar; sin cambio. | Comparar tupla sin construir/`uuid4`. **No aplicada (no justificada).** | `test_s3_s7`, `test_revision_consulta_no_devuelve_publicacion_obsoleta`. |
| R-Fuente | `evidencia` sha256 "autocreada"; `testigo` inyectado no de canal confiable; **hash autocreado no acredita origen real**; `verificar_acta` inyectado; `fitness.simular_auditoria.verificar` no valida `mesa`; ADR-008 sin `mesa_id`; no `_comprobar_conteos` re-verifica `acta.huella`. **Nota conocida.** | — | Coincidencia; no falso positivo. | Pendiente **P5**; canal confiable real pendiente; sin afirmar origen. | — | `tests` construyen `testigo=evidencia(...)`; `fitness` no modificado. |
| R-P6 | Conteos pequeños → inferencia. **Nota conocida.** | — | Coincidencia. | Pendiente **P6**; no se inventa umbral; sin listados individuales/identidades. | — | `test_s1` (`not hasattr(p,'filas') and not hasattr(p,'estudiantes')`). |
| R-Concurrencia | `_bloqueo` `RLock`; `_publicaciones` copia `MappingProxyType`; `PublicacionMesa` frozen; check+create atómico; `anterior.contenido()`. **Solo una instancia; no procesos; no fuente; no durabilidad.** | — | Coincidencia; no se promete durabilidad cross-process. | Pendiente producción. | — | `test_s3_s7_alias_repeticion_concurrente`. |
| R-No-efecto | "Ningún error devuelve conteos ni cambia estado, registros o actas." | — | Verificado para errores prescritos; ver D1/D2/D7 huecos de *tipo de excepción*, sin efecto. | — | — | `assert not s.publicaciones`, `tuple(s.publicaciones.values())==(p,)`. |
| Conformidad | P1–P4,P5,P6 y orden sintaxis→fuente/estado/acta→autorización→mesa→integridad→atomicidad presentes; `CONFLICTO_PUBLICACION`, `MESA_NO_*`, `RESULTADOS_NO_PUBLICADOS`, `ACTA_NO_DISPONIBLE`, `DATOS_INCONSISTENTES`, `FUENTE_NO_DISPONIBLE`, `APROBACION_REQUERIDA`, `ENTRADA_INVALIDA`, `ELECCION_NO_ENCONTRADA`. | — | Verificado; **P1–P6 no validadas**; `Catalogo` no integrado (D5); `FuenteSintetica` ad-hoc. | No aprobar; revisión humana pendiente. | — | `test_mesas`, `test_fuentes_mesa`, `test_resultados_mesa`, `e4-especifico.log`. |
| Regresiones | No regresión en `BASE..HEAD`; sólo adiciones; no test eliminado/`xfail`; emisión/estados/acta/MCP/`antes`/`fitness`/`calidad` intactos. 216→254 (E3)→257 (E4 working tree). T4 temporal registrado; T5 restaurado. | — | Verificado `git diff`. | Sin merge. | — | `python -m pytest -q`, `python calidad/verificar.py`. |

## Corrección funcional E4

No se modifica `src/votacion/mesas.py`, `src/votacion/fuentes_mesa.py`,
`src/votacion/resultados_mesa.py`: contrato E3 exacto + pruebas mandadas verdes;
**las 3 pruebas añadidas pasaron sin requerir modificar lógica**; no se inventa
corrección funcional; hallazgos D1–D8 quedan **pendientes de decisión humana** con
propuesta y prueba. Emisión de votos, estados, actas, MCP, pruebas preexistentes,
`antes/`, `fitness`, `calidad`, grabaciones, huellas, trazas y `q` intactos.

## Lista original `calidad/revision_pr.md` con estados reales

No se marca `[x]` sin revisión humana. Estados: `[ ]` pendiente; nota honesta.

- [ ] **Especificación y alcance autorizados; spec/plan/tasks cuando corresponda.**
  Pendiente. spec E2 "Borrador asistido por IA — pendiente de revisión del equipo";
  P1–P6 pendientes; operador confirmó hipótesis local P1–P6; **no aprobación de equipo**;
  alcance E3 sintético respetado; no se infiere autorización de commits.
- [ ] **Reutiliza dominio, contratos y ADR; no modifica reglas sin aprobación.**
  Reutiliza `EstadoEleccion`, `UUID`, `ErrorMesa`, `fitness.simular_auditoria.verificar`
  inyectado; no toca `estados/servicio/externos/dominio/eventos`; no amplía MCP; ADR
  003/006/007/008/011 intactos. Huecos D3/D4/D5. Pendiente revisión.
- [ ] **TDD rojo/verde verificable para comportamiento nuevo; pruebas previas intactas.**
  `t1-rojo`,T2–T5,`t4-rojo`,rojo→verde registrado; ninguna prueba previa borrada/`xfail`;
  3 pruebas E4 añadidas. Huecos D1–D8. Pendiente revisión.
- [ ] **Siete compuertas ejecutadas; alcance, versiones, fallos y métricas adjuntos.**
  7/7 `t6`,`e4`; versions pytest 9.1.1/pytest-cov 7.0.0/ruff 0.14.10/bandit 1.9.2/radon
  6.0.1; Python 3.12.16; fallos `t1`,`t4`,base histórica honesta; **no CI remota**;
  no silencia. Pendiente.
- [ ] **Cobertura >=85% del objetivo declarado; complejidad máxima B sin exclusiones.**
  95.73% (`e4.json`), Radon máx 10, sin exclusiones; cobertura no equivale corrección.
- [ ] **Hallazgos Bandit revisados con justificación concreta; no supresiones globales.**
  Bandit 0; no `nosec`; `--ignore-nosec`; sin cambios sensibles. Pendiente revisión humana.
- [ ] **Sin secretos ni datos personales; `q` y evidencias históricas intactos.**
  datos sintéticos; `q` no tocado; `antes/`; evidencias `t1..t6`,`base` no modificadas;
  sin secretos.
- [ ] **Dependencias legítimas, necesarias y fijadas; sin costos/API no autorizados.**
  sin nuevas dependencias; stdlib + `src.votacion`; `calidad/requirements.txt`.
- [ ] **Diferencia comprobación local de CI remota y deuda heredada de regresiones.**
  local verde ≠ CI; no prometer siete verdes; CI remota pendiente; deuda histórica honesta.
- [ ] **Diff revisado, riesgos explicados y aprobación humana antes de integrar.**
  diff revisado por asistente; riesgos documentados; **aprobación humana NO concedida;
  revisor humano pendiente; no merge; no push.**

## Revisión humana

Solicitada; **pendiente**. Otro integrante debe revisar `e4-diff.txt` contra spec P1–P6
y marcar la checklist original. No se inventa revisor ni fecha. **No integración.**
