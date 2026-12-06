# Revisión de la guía antes de implementar

Fuente: `C:/Users/Usuario/Downloads/Guia_Lab13_Pruebas_Seguridad_Evaluacion_LLM_2026B.pdf`.
SHA-256: 88aa280adaf54af64a06a7940b9d30fb1891f5fc5e93a55475bd8d596d5ab474.

La opción B de la página 14 exige ejecutar Promptfoo o Garak contra el asistente con un modelo real, incorporar los ataques exitosos al banco y medir ASR antes/después de las correcciones. La expresión relevante es «antes y después de sus correcciones». No condiciona ese reto a importar módulos de E4/E6 ni a esperar el trabajo de otros integrantes.

Las páginas 12–13 permiten adaptar el asistente propio de Labs 10–12, exigen datos ficticios y pruebas de guardrails. La página 10 diferencia el experimento automatizado real del ejemplo docente con decisiones grabadas. La página 14 presenta el reto por separado de los entregables E4 y E6.

Conclusión interpretativa: una V2 experimental independiente es compatible con el texto del reto si envuelve el asistente real, mide el mismo banco con un LLM real y atribuye sus controles al reto, sin presentarlos como E4/E6 del equipo. Esto no acredita la aprobación del docente ni sustituye los ejercicios de los compañeros. El nuevo encargo del usuario autoriza esta alternativa y sustituye para ella la condición anterior de esperar E4/E6. Se conservan los documentos y reportes anteriores como historia de aquella etapa.

Impedimento comprobado antes de implementar: una única solicitud mínima gratuita devolvió HTTP 429 RESOURCE_EXHAUSTED, cuota GenerateRequestsPerDayPerProjectPerModel-FreeTier, límite 20. RetryInfo=37749s. La ausencia de E4/E6 ya no bloquea este experimento; sí lo bloquea la cuota diaria agotada. No se hicieron más solicitudes al proveedor tras ese diagnóstico.
