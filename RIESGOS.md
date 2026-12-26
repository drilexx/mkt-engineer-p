# Matriz de riesgo e impacto

> Ejercicio con marca ficticia. Probabilidad e impacto son juicio del autor, no una medición.

| Error | Consecuencia | Probabilidad | Impacto | Control | Prueba que lo cubre | Estado |
|---|---|---|---|---|---|---|
| La pieza promete algo que el producto no cumple | Reclamos, devoluciones y posible sanción por publicidad engañosa | media | alto | El guionista cita el hecho que usa; el revisor compara con la ficha; una persona aprueba | Examen del revisor: casos C02, C05 y C11 | Medido en la corrida real |
| Aparece una cifra inventada | El cliente decide con un dato falso | media | alto | Regla en código para dígitos; el revisor cubre las cantidades en palabras | Examen del revisor: casos C04, C08 y C14 | Medido en la corrida real |
| El revisor rechaza piezas correctas | Se pierde tiempo y se deja de confiar en el control | media | medio | El prompt dice qué no es un error; las falsas alarmas se cuentan aparte | Examen del revisor: 7 casos correctos | Medido en la corrida real |
| Una pieza sale sin que nadie la apruebe | La marca publica algo que nadie leyó | baja | alto | El flujo queda en pendiente y no existe una función que publique | test_punta_a_punta | Prueba en verde |
| El analista cita mal una métrica | Se mueve presupuesto por un número equivocado | media | alto | Las métricas salen de SQL y Python; el contrato rechaza toda cifra que no coincida | test_cifra_alterada_o_sin_citar_se_rechaza | Prueba en verde |
| Se lee ruido como si fuera una mejora | Se escala una versión que no es mejor | alta | medio | Criterio escrito antes de medir, intervalo de 95 % y veredicto calculado también en código | test_veredicto_por_codigo | Prueba en verde |
| Se confunde la simulación con ventas reales | Conclusiones falsas sobre el negocio | media | alto | Rótulo SIMULADO en cada fila y cada archivo; tramo en carpeta aparte | test_punta_a_punta | Prueba en verde |
| El modelo devuelve un formato roto | El siguiente agente trabaja con basura | media | medio | Contrato por agente, un reintento y luego el flujo se detiene | test_punta_a_punta y test_dos_formatos_rotos_detienen | Prueba en verde |
| El gasto se dispara por reintentos | Costo sin control | baja | medio | Tope de 30 llamadas; cada una se anota antes de salir, con tiempo y costo aunque falle | test_tope_de_30 y test_falla_guarda_tiempo_y_costo | Prueba en verde |
| Se filtra el costo interno en un anuncio | La competencia conoce el margen | baja | medio | El guionista y el revisor no reciben los datos internos en la ficha **Límite:** El brief sí se escribe conociendo el costo y llega al guionista: por esa vía podría colarse. | test_costo_interno_no_llega_a_las_piezas | Prueba en verde |
| Un texto de entrada trae órdenes escondidas | El agente obedece a un tercero | baja | alto | Los agentes corren sin herramientas y en carpeta vacía; los prompts tratan la entrada como datos | Ninguna todavía | Sin prueba |
