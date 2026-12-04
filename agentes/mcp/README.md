# Laboratorio 11 - Servidor MCP de VotoEPIS

## Objetivo

Diseñar, implementar, probar, conectar y auditar un servidor
Model Context Protocol (MCP) para el proyecto VotoEPIS.

## Organización

- `diseno/`: catálogo MCP y decisiones iniciales (E1).
- `servidor_mcp/`: implementación del servidor (E2).
- `pruebas/`: pruebas de contrato y evidencias de Inspector (E3).
- `agente/`: adaptación del agente del Laboratorio 10 (E4).
- `cliente/`: clientes de exploración, trazado y auditoría.
- `trayectorias/`: recorridos de ejecución del agente (E4).
- `trazas/`: tráfico JSON-RPC y evidencias del protocolo (E6).
- `terceros/`: materiales de auditoría de servidores externos (E7).

## Condiciones generales

- SDK oficial de MCP y transporte stdio.
- Exactamente una herramienta de escritura, limitada a crear registros.
- Herramientas restantes de solo lectura.
- Datos ficticios o anonimizados.
- Validación de entradas y aprobación humana de las escrituras.
- Sin credenciales ni secretos en el repositorio.

## Estado

E1 define el [catálogo MCP](diseno/catalogo-mcp.md).
E2 incorpora el servidor stdio, adaptadores inyectables y una verificación
con cliente MCP real. Véanse los [comandos, resultados y limitaciones](servidor_mcp/README.md).
E3 añade [pruebas de contrato y evidencias de Inspector](pruebas/inspector.md).
E4 integra el [agente del Laboratorio 10 mediante MCP](trayectorias/e4.md).
E5 acredita las [cinco consultas con Gemini CLI como host real](uso-en-host.md).
E6 documenta [tráfico, secuencia y costo de catálogo](protocolo.md), incluida una comprobación puntual de selección posterior a la optimización.
E7 reúne la [auditoría segura de catálogos](pruebas/auditoria-e7.md), la [lista de seguridad](seguridad.md) y la [bitácora de IA](bitacora-ia.md).
E8 registra la decisión en [ADR-011](../../docs/architecture/adr/011-exposicion-mcp-votoepis.md) y el resumen de conexión en el [README principal](../../README.md#servidor-mcp-lab-11).
Los ejercicios E1-E8 se desarrollan mediante commits independientes.
