# Asistencia a eventos (Google Forms + Drive + QR)

Programa en Python para **Google Colab** que se usa al ir a eventos (charlas, talleres y terrenos) para **tomar la lista de asistencia** con un Google Form y, al mismo tiempo, **dejar todo ordenado en el Drive del equipo** respetando la jerarquía de carpetas.

Con solo indicar la **fecha**, el **tipo de actividad** y el **nombre del evento**, el programa:

1. Busca la estructura de carpetas del año y el mes. La encuentra aunque esté compartida contigo o en una unidad compartida.
2. Crea la carpeta del evento en el lugar que corresponde.
3. Copia el **Form de asistencia tipo** y cambia la fecha y el nombre del evento en el título, la descripción y las preguntas.
4. **Publica** el Form para que acepte respuestas.
5. Genera un **código QR** con el link para llenar el Form, con un logo al centro (opcional).
6. Crea un **Documento de Google** a partir de un documento tipo, con el QR y el título del evento listos para imprimir.

## Horas hombre que ahorra

Esta es una **estimación** del tiempo que toma preparar la asistencia de un evento a mano, comparado con el programa. Ajusta los minutos y la cantidad de eventos a la realidad de tu equipo.

| Tarea por evento | A mano (aprox.) | Con el programa |
|---|---|---|
| Buscar la carpeta del año, mes y tipo, y crear la carpeta del evento con el nombre correcto | 3 min | automático |
| Copiar el Form tipo, renombrarlo y cambiar fecha y evento en el título, la descripción y las preguntas | 5 min | automático |
| Publicar el Form y copiar el link para asistentes | 2 min | automático |
| Generar el QR y ponerle el logo | 5 min | automático |
| Copiar el documento tipo, cambiar el título, reemplazar los 2 QR y dejarlo en la carpeta | 5 min | automático |
| Completar los datos y ejecutar la celda | — | 1 a 2 min |
| **Total por evento** | **≈ 20 min** | **≈ 2 min** |

**Ahorro estimado: unos 18 minutos por evento.** Además se evitan errores de nombres y archivos guardados en carpetas equivocadas.

| Eventos al mes | Horas hombre ahorradas al mes | Al año |
|---|---|---|
| 10 | ≈ 3 h | ≈ 36 h |
| 20 | ≈ 6 h | ≈ 72 h |
| 40 | ≈ 12 h | ≈ 144 h |

Fórmula: `horas ahorradas = eventos × 18 min ÷ 60`.

## Jerarquía de carpetas

```
2026 Informes RM/
└── 12 - Diciembre 2026/
    ├── Talleres y Charlas - Diciembre 2026/
    ├── Terrenos - Diciembre 2026/
    │   └── 03 Diciembre 2026 - Feria Ciudadana/                 ← carpeta del evento (la crea el programa)
    │       ├── 03 Diciembre 2026 - Asistencia - Feria Ciudadana     (Google Form)
    │       └── 03 Diciembre 2026 - Asistencia QR - Feria Ciudadana  (Documento con el QR)
    └── Talleres y Charlas Terceros - Diciembre 2026/
```

- Si no existe la carpeta del **año**, el programa se detiene sin crear nada.
- Si falta la carpeta del **mes** o la del **tipo de actividad**, pregunta antes de crearla.
- Si el Form o el documento QR ya existen en la carpeta del evento, no los duplica.

## Requisitos

- Una cuenta de Google con acceso de **Editor** a la carpeta `AAAA Informes RM`.
- Un **proyecto de Google Cloud** (gratis) con estas dos APIs habilitadas:
  - [Google Drive API](https://console.cloud.google.com/apis/library/drive.googleapis.com)
  - [Google Forms API](https://console.cloud.google.com/apis/library/forms.googleapis.com)
- Un **Form tipo** de asistencia cuyo título tenga la forma `DD Mes AAAA - Nombre del evento`, por ejemplo `05 Noviembre 2026 - Charla de ejemplo`.
- Un **Documento de Google tipo** que contenga:
  - un texto con la forma `DD Mes AAAA - Nombre del evento`, que se reemplaza por el del evento;
  - una imagen **cuadrada**, que se reemplaza por el QR.
- Opcional: un **logo** en PNG o JPG guardado en Drive para el centro del QR.

No hace falta escribir correos ni contraseñas en el código. El inicio de sesión se hace con la ventana de Google que abre Colab.

## Configuración (una sola vez)

1. Abre `asistencia_eventos.ipynb` en [Google Colab](https://colab.research.google.com). Usa **Archivo → Subir notebook**, o abre el archivo desde GitHub.
2. Completa la sección **CONFIGURACIÓN FIJA** del código:

| Variable | Qué poner |
|---|---|
| `FORM_TIPO_ID` | ID del Form tipo: la parte `<ID>` de `https://docs.google.com/forms/d/<ID>/edit`. El link `/viewform` no sirve. |
| `PROYECTO_GCP` | ID de tu proyecto de Google Cloud, por ejemplo `mi-proyecto-asistencia`. |
| `DOC_TIPO_ID` | ID del documento tipo: la parte `<ID>` de `https://docs.google.com/document/d/<ID>/edit`. |
| `LOGO_ID` | ID o link de la imagen del logo en Drive. Déjalo en `""` para generar el QR sin logo. |
| `GUARDAR_PNG` | `True` si además quieres guardar el QR como imagen PNG suelta. |

## Uso

1. En el formulario de la celda completa:
   - **usar_hoy**: viene marcado y usa la fecha de hoy (hora de Chile). Desmárcalo para elegir otra fecha en el calendario.
   - **tipo_actividad**: Talleres y Charlas, Terrenos, o Talleres y Charlas Terceros.
   - **nombre_evento**: el nombre de la actividad.
2. Ejecuta la celda ▶ y, la primera vez, autoriza el acceso con tu cuenta de Google.
3. Al terminar verás:
   - el link a la carpeta del evento;
   - el link para editar el Form;
   - el **link para los asistentes**;
   - el link al **Documento QR**;
   - una vista previa del QR.

## Compartir el programa con colegas

Cada colega usa su propia cuenta de Google. El dueño del proyecto de Google Cloud debe hacer lo siguiente:

1. En [IAM del proyecto](https://console.cloud.google.com/iam-admin/iam), presionar **Otorgar acceso**, agregar el correo del colega y darle el rol **Consumidor de Service Usage** (*Service Usage Consumer*).
2. Compartir con el colega:
   - el Form tipo, como **Editor**;
   - el documento tipo y el logo, como **Lector**;
   - la carpeta `AAAA Informes RM`, como **Editor**.

Si el colega ve el error `USER_PROJECT_DENIED`, le falta el paso 1. Después de recibir el permiso, debe usar **Entorno de ejecución → Desconectar y borrar el entorno de ejecución** en Colab y ejecutar de nuevo.

## Problemas frecuentes

| Mensaje | Solución |
|---|---|
| `... API has not been used in project ...` | Habilita la API indicada (Drive o Forms) en tu proyecto de Google Cloud y espera unos minutos. |
| `USER_PROJECT_DENIED` | Falta el rol *Service Usage Consumer* para esa cuenta (ver la sección "Compartir el programa con colegas"). |
| `No se encontró la carpeta 'AAAA Informes RM'` | La carpeta no está compartida con la cuenta que usas, o el nombre no es exactamente ese. |
| `No se pudo abrir el Form tipo` | Revisa `FORM_TIPO_ID` y que la cuenta pueda editar ese Form. |
| `rateLimitExceeded` | Espera un minuto y vuelve a ejecutar. El programa ya reintenta automáticamente. |

## Archivos

- `asistencia_eventos.ipynb`: el notebook listo para abrir en Colab.
- `crear_asistencia_colab.py`: el mismo código como texto, para pegarlo en una celda de Colab.
