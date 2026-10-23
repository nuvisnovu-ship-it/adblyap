<p align="center">
  <img src="logo/logo512.png" width="120" alt="AdBlyap">
</p>

<h1 align="center">AdBlyap</h1>
<p align="center">Bloqueador de anuncios y rastreadores para <b>Chrome / Edge</b>, <b>Windows</b> y <b>Android</b>.</p>

---

## Qué incluye

| Plataforma | Qué es | Descarga |
|---|---|---|
| **Chrome / Edge** | Extensión Manifest V3 | `AdBlyap-extension.zip` |
| **Windows** | Instalador con asistente (`.exe`) | `AdBlyap-Setup.exe` |
| **Android** | Navegador ligero con AdBlyap integrado (`.apk`) | `AdBlyap-android.apk` |

Todo se descarga desde la pestaña **Releases** del repositorio (o desde **Actions → Artifacts** en cada compilación).

## Cómo bloquea

- **~167 000 dominios** de anuncios y rastreadores (listas de AdGuard + lista propia), agrupados para entrar
  en el límite de reglas de Chrome (17 563 reglas de las 30 000 garantizadas).
- **Reglas por ruta** (`/ads/`, `/pagead/`, píxeles de seguimiento…) con excepciones para no romper sitios.
- **Ocultado de elementos**: banners, contenedores de anuncios y widgets de contenido patrocinado.
- **YouTube**: elimina los datos de anuncios del reproductor, oculta espacios publicitarios y salta los que se cuelen.
- **Pausa por sitio** con un clic si alguna página no funciona bien.
- Android: además bloquea pop-ups automáticos, redirecciones a dominios de anuncios y esquemas `intent:`/`market:`.

## Instalación

### Windows (recomendado)
1. Ejecuta `AdBlyap-Setup.exe` y sigue el asistente (no pide permisos de administrador).
2. En el último paso pulsa **Abrir Chrome** (o Edge). La ruta de la extensión ya está en el portapapeles.
3. Activa **Modo de desarrollador** → **Cargar descomprimida** → pega la ruta con `Ctrl+V`.

> Chrome y Edge no permiten instalar extensiones en silencio desde fuera de su tienda, por eso este paso es
> manual (una sola vez). Windows puede mostrar el aviso de SmartScreen porque el `.exe` no está firmado:
> «Más información → Ejecutar de todas formas».

### Chrome / Edge sin instalador
Descomprime `AdBlyap-extension.zip` en una carpeta fija y cárgala en `chrome://extensions` con *Cargar descomprimida*.

### Android
1. Descarga `AdBlyap-android.apk` en el teléfono.
2. Permite «instalar apps desconocidas» para tu navegador/gestor de archivos y ábrelo.
3. Abre **AdBlyap**. El escudo de la barra superior muestra los anuncios bloqueados en la página y,
   al tocarlo, pausa la protección en ese sitio.

## Compilación automática (GitHub Actions)

`.github/workflows/build.yml` compila en cada `push`:

- `extension` → valida reglas/manifest y empaqueta el `.zip`.
- `android` → compila el `.apk` con Gradle.
- `windows` → compila `AdBlyap-Setup.exe` con PyInstaller.

Para publicar una versión:

```bash
git tag v1.3.0
git push origin v1.3.0
```

Eso crea un **Release** con los tres archivos adjuntos.

### Firma del APK (opcional pero recomendada)

Sin configurar nada, el workflow genera una clave temporal: el APK se instala, pero cada compilación queda
firmada con una clave distinta, así que **no se puede actualizar encima de otra versión**. Para tener una
clave fija:

```bash
keytool -genkeypair -v -keystore adblyap.jks -alias adblyap -keyalg RSA -keysize 2048 -validity 10000
base64 -w0 adblyap.jks        # copia la salida
```

En **Settings → Secrets and variables → Actions** crea:
`KEYSTORE_BASE64` (la salida de arriba), `KEYSTORE_PASSWORD` y `KEY_ALIAS` (`adblyap`).
Guarda el `.jks` en un lugar seguro: si lo pierdes, no podrás publicar actualizaciones.

## Actualizar las listas de bloqueo

```bash
npm install @adguard/dnr-rulesets
pip install pillow
python tools/build_rules.py          # regenera extensión + Android
python tools/sync_android_assets.py  # sincroniza scripts e iconos de Android
python tools/validate_extension.py   # comprueba los límites de Chrome
```

El workflow `update-rules.yml` lo hace solo el día 1 de cada mes y abre un Pull Request
(requiere activar *Settings → Actions → General → Allow GitHub Actions to create and approve pull requests*).

## Estructura

```
extension/    Extensión de Chrome/Edge (Manifest V3)
android/      Proyecto Android (navegador con WebView, Java)
installer/    Instalador de Windows (Python + Tkinter → PyInstaller)
tools/        Generadores de reglas y validadores
logo/         Logo e iconos
```

## Si un sitio no funciona

Pausa AdBlyap en ese sitio (popup de la extensión, o tocar el escudo en Android). Si es un fallo de las
listas, abre un *issue* con la dirección del sitio.

## Licencia

GPL-3.0. Incluye datos derivados de los filtros de AdGuard; ver [NOTICE.md](NOTICE.md).

## Subir a GitHub (un solo paso)

En Windows, con [Git](https://git-scm.com/download/win) instalado, haz doble clic en `publicar.bat`.
Si tienes [GitHub CLI](https://cli.github.com/) crea el repositorio privado y sube todo solo; si no,
te pide la URL de un repositorio vacío.

> No uses «Upload files» de la web de GitHub: no sube la carpeta oculta `.github` (los workflows)
> y por eso no compilaría nada.
