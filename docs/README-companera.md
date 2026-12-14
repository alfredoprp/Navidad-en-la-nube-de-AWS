# Santa Cloud · Guía para revisar el proyecto

Puedes revisar el proyecto desde tu computadora aunque el resto del equipo esté desconectado. Elige hasta dónde quieres llegar.

| Objetivo | Qué necesitas | Pasos |
|---|---|---|
| Leer el código y preparar la exposición | Navegador y cuenta de GitHub invitada | 1 |
| Abrir una copia en Windows | Git y, si quieres, VS Code | 1 y 2 |
| Probar la aplicación con datos temporales | Python 3.12, PowerShell y Chrome o Edge | 1 a 3 |
| Colaborar en el código | Permiso de escritura y tu identidad de Git configurada | 4 |

**Para la prueba local no necesitas cuenta de AWS, credenciales, AWS CLI, SAM ni Docker.** La aplicación desplegada y el repositorio tienen accesos independientes.

## 1. Acepta la invitación de GitHub

1. Comparte tu nombre de usuario de GitHub con la persona que administra el repositorio privado.
2. Inicia sesión con la cuenta invitada y acepta la invitación desde el correo o las notificaciones de GitHub.
3. Abre [Navidad-en-la-nube-de-AWS](https://github.com/alfredoprp/Navidad-en-la-nube-de-AWS) y selecciona la rama `main`. Si aparece 404, comprueba la cuenta y la invitación.

Para preparar la defensa, empieza por la [presentación](Santa-Cloud.pdf) y el [guion](guion.md). Compara el [informe durante el sabotaje](../evidencias/04-durante.json) con el [informe tras la recuperación](../evidencias/07-despues.json). Las mil solicitudes volvieron a coincidir con el CSV oficial.

Para revisar cómo funciona, sigue el recorrido de una solicitud desde [la interfaz](../frontend/app.js) hasta [la API](../backend/crud/app.py), [el registro de cambios](../backend/stream/app.py) y [la recuperación](../backend/restore.py). La [plantilla SAM](../infra/template.yaml) define los recursos y permisos de AWS.

## 2. Descarga tu copia en Windows

Instala [Git para Windows](https://git-scm.com/download/win) y, si lo prefieres, [Visual Studio Code](https://code.visualstudio.com/). Cierra y vuelve a abrir PowerShell. Ejecuta este bloque **solo la primera vez**.

```powershell
git --version
Set-Location $HOME
git clone https://github.com/alfredoprp/Navidad-en-la-nube-de-AWS.git
Set-Location .\Navidad-en-la-nube-de-AWS
git status -sb
code .
```

Si Git solicita iniciar sesión, elige tu cuenta invitada en el navegador. Si `code` no se reconoce, abre VS Code, selecciona **Archivo → Abrir carpeta** y elige `Navidad-en-la-nube-de-AWS` dentro de tu carpeta de usuario.

## 3. Prueba la aplicación sin tocar AWS

Instala [Python 3.12 para Windows](https://www.python.org/downloads/windows/) y activa la opción de añadir Python al PATH si aparece. En VS Code abre **Terminal → Nueva terminal** y selecciona PowerShell. Comprueba que estás en la carpeta que contiene `README.md`, `frontend` y `tests`.

```powershell
python --version
```

Debe aparecer `Python 3.12.x`. Si tienes varias versiones y `py -3.12 --version` funciona, puedes sustituir la primera línea del siguiente bloque por `py -3.12 -m venv .venv`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install boto3
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Espera a que las seis pruebas terminen con **OK**. Después inicia el servidor local.

```powershell
.\.venv\Scripts\python.exe tests/recorrido.py
```

1. Deja la terminal abierta y entra en [http://127.0.0.1:8741/](http://127.0.0.1:8741/) en una sola pestaña. Usa esta dirección en lugar de abrir `index.html` directamente.
2. El inicio de sesión se simula automáticamente. La prueba empieza con una tabla vacía y usa una solicitud ficticia, `NAV-9001`. Es normal que no aparezcan las 1.000 filas de AWS.
3. Busca **Prueba local superada · Santa Cloud** y las 13 comprobaciones. Puedes compararlas con la [captura de referencia](../evidencias/17-recorrido-local.jpg). El error 409 por ID duplicado forma parte de la prueba.
4. Prueba los formularios si quieres. Al recargar se reinician los datos en memoria y se repite el recorrido. Pulsa **Ctrl+C** en la terminal para cerrar el servidor.

Si falta `boto3`, repite la instalación con el mismo ejecutable de `.venv`. Si el puerto 8741 está ocupado, comprueba si ya tienes el servidor abierto en otra terminal. Para repetir la prueba otro día basta con ejecutar el comando del servidor desde la carpeta del proyecto.

**Opcional.** Con [Node.js](https://nodejs.org/) también puedes comprobar la interfaz desde la terminal sin instalar paquetes de npm.

```powershell
node --check frontend/app.js
node tests/frontend.cjs
```

Para practicar los dos sabotajes con las 1.000 solicitudes, sigue el [recorrido del reto con resultados esperados](README-demostracion.md). Puedes ejecutar los tres ejemplos en memoria sin acceder a AWS.

## 4. Actualiza tu copia y coordina los cambios

Antes de trabajar, vuelve a la carpeta del proyecto y revisa el estado.

```powershell
Set-Location "$HOME\Navidad-en-la-nube-de-AWS"
git status -sb
```

Si estás en `main` y no hay archivos modificados, descarga los cambios con `git pull --ff-only origin main`. Si tienes cambios pendientes o Git indica que las ramas han divergido, conserva tu trabajo y coordina la integración con el equipo.

Si solo estás revisando, puedes terminar aquí. Para aportar cambios, comprueba tu autoría con `git var GIT_AUTHOR_IDENT`. Usa tu propia identidad y coordina los archivos con el equipo. Este es un ejemplo para una edición del README.

```powershell
git diff -- README.md
git add -- README.md
git status
git diff --cached
```

Revisa que se incluya únicamente tu cambio y que estés dentro del plazo del reto. Solo entonces ejecuta los dos comandos siguientes.

```powershell
git commit -m "docs: aclarar los pasos de revisión local"
git push origin main
```

El plazo del equipo termina el **14 de diciembre de 2026 a las 23:59 de Ecuador continental**. Evita cualquier commit posterior. No fuerces la subida ni reescribas el historial.

## Qué pertenece al entorno compartido

- Conserva intacto el [CSV oficial](../data/dataset_navidad_2026.csv). No lo vuelvas a guardar desde Excel.
- Mantén fuera de tus cambios las credenciales, `.env`, `.venv`, `.aws-sam`, `samconfig.toml` y la configuración generada de `frontend/config.js`.
- [Santa Cloud en AWS](https://d3o0y8bfj082kg.cloudfront.net/) requiere un usuario propio de Cognito. Todos los operadores pueden modificar datos reales. Para practicar usa la prueba local.
- El [README técnico](../README.md) incluye instrucciones de despliegue, carga, simulación de sabotaje y restauración. Esas operaciones afectan al entorno compartido y quedan fuera de la revisión local.
