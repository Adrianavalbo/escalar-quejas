# Guion del video: Práctica 1 (3 a 5 minutos, sin cortes)

**Antes de grabar**
- Abre la app en línea: **https://escalar-quejas.streamlit.app/**. Hazlo unos minutos antes, porque si nadie la usó en días tarda unos 30 segundos en despertar. Si falla el internet, usa `Abrir app.bat` como respaldo: funciona igual.
- Ten abierto `reporte/video_casos.txt` para copiar los textos.
- Haz una prueba con cualquier texto antes de grabar y luego presiona **Limpiar**: la primera respuesta tarda un poco más porque carga el modelo.
- Deja la app en modo claro. Si quieres, en la sección 1 puedes mostrar el interruptor 🌙 Oscuro y regresarlo a claro.
- Graba la pantalla completa con tu voz (por ejemplo, con la Barra de juegos de Windows: Win + Alt + R).

---

## 1. Presentación (0:00 a 0:35)
**En pantalla:** la app vacía, con la barra de direcciones del navegador visible.

> Hola, soy Adriana Valdez. Esta es mi práctica 1: una aplicación que decide si la queja de un consumidor sobre un producto financiero debe escalarse hoy a una persona o puede esperar en la fila normal, unos 10 días.
>
> La app está publicada en internet, en escalar-quejas.streamlit.app, así que cualquiera puede usarla sin instalar nada ni programar.
>
> El modelo lo entrené desde cero con TF-IDF y una red neuronal densa, sin modelos de lenguaje ni servicios preentrenados. Usé 549 quejas reales de la base pública de la CFPB de Estados Unidos, que etiqueté yo sola en unas 7 horas.

## 2. Por qué el umbral es 14 % (0:35 a 1:05)
**En pantalla:** abre "¿Cómo decide?" al final de la app.

> Lo importante es el costo de equivocarse. Si una queja urgente se queda en la fila normal, la persona puede perder su casa, su auto o acumular cargos y registros negativos. Por eso fijé que ese error cuesta 5 veces más que atender antes una queja que no era urgente.
>
> Con ese costo, el umbral que minimiza el costo esperado en validación es de 14 %. Si la probabilidad de urgencia pasa de 14 %, la app escala.

## 3. Caso nuevo urgente (1:05 a 1:50)
**En pantalla:** pega el caso 1 de `video_casos.txt` y presiona **Decidir**.

> Esta queja nunca la etiqueté ni se usó para entrenar ni para evaluar. Dice que el cobrador lo acosa con llamadas y que mandó grúas para llevarse su camioneta.

**Señala con el cursor:** el resultado, la probabilidad, el umbral y el tiempo.

> La app dice ESCALAR, con una probabilidad de 32 % frente a un umbral de 14 %, y responde en milisegundos. Es correcto según mi guía: hay riesgo de perder un bien y hay acoso.

## 4. Caso nuevo no urgente (1:50 a 2:20)
**En pantalla:** presiona **Limpiar**, pega el caso 2 y presiona **Decidir**.

> Esta otra queja nueva es una carta plantilla que cita leyes del reporte de crédito, sin ningún daño urgente.

> Aquí dice NO ESCALAR, con 1 %. O sea, no escala todo.

## 5. Entrada fuera de dominio (2:20 a 2:55)
**En pantalla:** presiona **Limpiar**, pega el caso 3 (la queja en español) y presiona **Decidir**.

> Ahora una queja urgente, pero en español. El modelo solo se entrenó con quejas en inglés.

> La app no decide: avisa que el texto no parece estar en inglés y lo manda a revisión humana. Abajo se ve que el modelo, sin el filtro, habría dicho ESCALAR. Ese número no significa nada, porque el texto no se parece a los datos de entrenamiento. Probé 10 entradas de este tipo y rechazó 9.

## 6. Caso donde se equivoca (2:55 a 3:35)
**En pantalla:** presiona **Limpiar**, pega el caso 4 (la reseña del teléfono) y presiona **Decidir**.

> Esta es la que no rechazó: una reseña de un teléfono. No es una queja financiera, así que debería rechazarla.

> La app dice ESCALAR con 36 %. Se equivoca porque el filtro revisa el idioma y el vocabulario, pero no el tema: la reseña está en inglés y usa palabras de queja. Además, como el umbral es bajo, casi cualquier queja lo supera.

## 7. Resultados y cuándo no usarla (3:35 a 4:20)
**En pantalla:** puedes mostrar la tabla de costos del PDF (sección 4) o quedarte en la app.

> En el conjunto de prueba, que corrí una sola vez, el modelo detecta 48 de 50 quejas urgentes y cuesta 417 por cada 1000 quejas. Escalar todo costaría 640 y no escalar nada, 1,799.
>
> El precio es que escala alrededor del 69 % de las quejas. Si el equipo no puede atender ese volumen el mismo día, el umbral tendría que volver a elegirse.
>
> No hay que usarla con textos en otro idioma, con mensajes que no sean quejas financieras, ni como única decisión cuando hay amenazas legales o de salud. Además, las etiquetas son de una sola persona, así que reflejan mi criterio. Todo eso está explicado en el PDF, y la app se puede probar en escalar-quejas.streamlit.app. Gracias.

---

**Duración aproximada:** 4 min 30 s. Si te pasas de 5 minutos, acorta la sección 2 o la 7; no quites la 6.
