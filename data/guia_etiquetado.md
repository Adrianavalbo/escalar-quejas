# Guía de etiquetado: ¿esta queja debe escalarse a una persona de inmediato?

**Contexto de uso.** Un equipo de atención recibe cientos de quejas al día. La aplicación decide cuáles pasan a la fila prioritaria, donde una persona las atiende el mismo día. Las demás van a la fila normal, con respuesta en días.

**Pregunta para cada texto:** *si esta queja espera 10 días en la fila normal, ¿la persona sufre un daño serio o irreversible?*

## ESCALAR (1): basta con que se cumpla UNO de estos puntos

| # | Criterio | Señales típicas en inglés |
|---|----------|---------------------------|
| E1 | Pérdida inminente o en curso de vivienda, vehículo o bienes | foreclosure, sale date, eviction, repossess, tow, auction |
| E2 | No tiene acceso a su dinero **ahora** y eso le impide cubrir necesidades | account frozen/closed/locked, funds held, can't pay rent, bills, food, medicine |
| E3 | Fraude, robo de identidad o cargos no autorizados **sin resolver**, con dinero perdido (sin dinero perdido no cuenta; ver regla 5) | scam, stolen, unauthorized, identity theft, drained my account |
| E4 | Persona vulnerable afectada | elderly, disabled, cancer, hospital, veteran / servicemember, domestic violence |
| E5 | Acoso o amenazas | threatened arrest/jail, calls at work, harassment, abusive |
| E6 | Plazo cercano con consecuencia grave | court date, closing in X days, deadline, garnishment |

## NO ESCALAR (0)

- Deudas en cobranza que la persona dice no deber (incluido robo de identidad) cuando **no** hay dinero perdido, embargo ni acoso.
- Disputas rutinarias del reporte de crédito ("inaccurate", "15 USC 1681", cartas plantilla) **sin** daño urgente descrito.
- Mal servicio, demoras, falta de respuesta, molestia general.
- Cargos o comisiones pequeñas, o problemas ya resueltos o pasados.
- Solicitudes de información o aclaración.

## Reglas de desempate

1. Juzga **solo con el texto**, no con lo que supones que pasó.
2. Una amenaza vaga ("I will sue") no cuenta como E5. Lo que cuenta es la amenaza del *acreedor o cobrador*.
3. Si el daño grave ya ocurrió hace meses y la persona solo pide corrección, la etiqueta es 0.
4. Si después de unos 20 s sigues dudando, marca **Dudoso**. Esos casos se reportan como "etiqueta ambigua" y no entran al entrenamiento.
5. *(Aclaración del 26-nov-2026, tras 150 etiquetas.)* E3 se aplica literal: robo de identidad o deuda ajena **sin** dinero perdido es 0, salvo que se cumpla otro criterio (por ejemplo E5, acoso, o E6, embargo). Las etiquetas afectadas se revisaron con esta regla.
