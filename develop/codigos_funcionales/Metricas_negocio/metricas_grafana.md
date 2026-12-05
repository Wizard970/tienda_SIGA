# Consultas Analíticas 

1. **CUantas inscripciones se concretan**
* **¿Para qué sirve?**   Permite saber qué porcentaje de alumnos que apartaron un lugar realmente completaron el pago antes de que expirara su tiempo.Permitira saber a las instituciones  si los tiempos son justos o deben ser modificados
* **Visualización recomendada:** Stat o Gauge (Porcentaje).

```sql
SELECT 
    COUNT(*) FILTER (WHERE estado = 'activa') AS confirmadas,
    COUNT(*) FILTER (WHERE estado = 'expirada') AS expiradas,
    ROUND(
        (COUNT(*) FILTER (WHERE estado = 'activa')::NUMERIC / NULLIF(COUNT(*), 0)) * 100, 
        2
    ) AS tasa_conversion_porcentaje
FROM inscripcion_grupo
WHERE estado IN ('activa', 'expirada');
```

2. **Ocupación Global por Institución (Cupos)**
* **¿Para qué sirve?** esta metrica tendria dos versiones, operativas para nosotros, podriamos saber las instituciones que mas alcance tienen en nuestra plataforma, mientras que para la gui podria hacerse una version para que cada institucion pueda tener un registro de como va el negocio
* **Visualización recomendada:** Bar chart o Table.

```sql
SELECT 
    i.nombre AS institucion,
    SUM(g.cupo_maximo) AS cupo_total_ofertado,
    SUM(g.cupo_ocupado) AS cupo_total_ocupado,
    ROUND(
        (SUM(g.cupo_ocupado)::NUMERIC / NULLIF(SUM(g.cupo_maximo), 0)) * 100, 
        2
    ) AS porcentaje_ocupacion
FROM grupo g
JOIN institucion i ON i.id = g.institucion_id
WHERE g.estado = 'abierto'
GROUP BY i.nombre
ORDER BY porcentaje_ocupacion DESC;
```

3. **Ingresos Recaudados vs. Reembolsados **
* **¿Para qué sirve?** observamos si no hubo picos de rembolso
* **Visualización recomendada:** Time series (para ver la evolución en el tiempo) o Stat.

```sql
SELECT 
    i.nombre AS institucion,
    p.metodo,
    SUM(p.monto) AS total_recaudado,
    SUM(p.monto_reembolsado) AS total_reembolsado,
    SUM(p.monto - p.monto_reembolsado) AS ingreso_neto
FROM pago p
JOIN institucion i ON i.id = p.institucion_id
WHERE p.estado IN ('pagado', 'reembolsado')
  AND p.fecha_pago IS NOT NULL
GROUP BY i.nombre, p.metodo
ORDER BY ingreso_neto DESC;
```

 

4. **Tasa de Éxito por Pasarela de Pago**
* **¿Para qué sirve?**  Permite saber qué método de pago prefieren los usuarios y cuál tiene más fallos (pagos pendientes o fallidos). Útil para decidir con qué pasarela negociar mejores comisiones.
* **Visualización recomendada:** Pie chart o Bar chart.

```sql
SELECT 
    COALESCE(pasarela, 'caja_efectivo') AS pasarela,
    COUNT(*) AS total_intentos,
    COUNT(*) FILTER (WHERE estado = 'pagado') AS exitosos,
    COUNT(*) FILTER (WHERE estado IN ('fallido', 'vencido')) AS fallidos,
    ROUND(
        (COUNT(*) FILTER (WHERE estado = 'pagado')::NUMERIC / COUNT(*)) * 100, 
        2
    ) AS tasa_exito_porcentaje
FROM pago
GROUP BY COALESCE(pasarela, 'caja_efectivo')
ORDER BY total_intentos DESC;
```

 
5. **Demanda Académica por Área de Conocimiento**
* **¿Para qué sirve?** Mide qué áreas son las más solicitadas por los alumnos.   
* **Visualización recomendada:** Bar chart  

```sql
SELECT 
    a.nombre AS area,
    COUNT(e.id) AS total_inscripciones,
    SUM(g.precio) AS ingreso_potencial
FROM inscripcion_grupo e
JOIN grupo g ON g.id = e.grupo_id
JOIN curso c ON c.id = g.curso_id
JOIN area a ON a.id = c.area_id
WHERE e.estado = 'activa'
GROUP BY a.nombre
ORDER BY total_inscripciones DESC;
```

 