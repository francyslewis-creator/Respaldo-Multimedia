# Respaldo Multimedia para Windows — prototipo 0.1

## Qué hace
- Se ejecuta desde una memoria USB.
- Examina carpetas habituales del usuario actual: Pictures, Videos, Music, Downloads, Desktop, Documents y equivalentes dentro de OneDrive.
- Copia fotos, vídeos y audio a `Respaldo_Multimedia\EQUIPO\USUARIO`.
- No borra ni modifica los originales.
- Evita duplicados verificando tamaño y SHA-256.
- Si encuentra un archivo distinto con el mismo nombre, conserva ambas versiones.
- Registra errores de permisos o lectura.

## Límites de esta primera versión
- No se ejecuta automáticamente al conectar el USB: hay que abrir `RespaldoMultimedia.exe`.
- Solo examina las carpetas habituales indicadas; no recorre todo el disco.
- Requiere que la unidad USB tenga espacio suficiente.
- No puede copiar archivos a los que la cuenta actual de Windows no tenga acceso.
- La primera ejecución puede tardar porque calcula hashes para verificar las copias.

## Crear el EXE (se hace una vez en una PC Windows)
1. Instalar Python 3 desde https://www.python.org/downloads/windows/
   Durante la instalación, marcar "Add Python to PATH".
2. Copiar `main.py` a una carpeta de trabajo en Windows.
3. Abrir CMD en esa carpeta y ejecutar:
   `py -m pip install pyinstaller`
4. Ejecutar:
   `py -m PyInstaller --onefile --windowed --name RespaldoMultimedia main.py`
5. El EXE aparecerá en `dist\RespaldoMultimedia.exe`.
6. Copiar ese EXE a la raíz de la memoria USB.

## Uso
Conectar la memoria USB y abrir `RespaldoMultimedia.exe`.
Revisar el destino mostrado y pulsar "Iniciar respaldo".

## Recomendación
Probar primero con una memoria vacía y algunos archivos no importantes. Abrir varios archivos copiados y comprobar que se reproducen correctamente antes de confiarle un respaldo grande.

## Alternativa si no tienes una PC Windows para compilar
El proyecto incluye `.github/workflows/build-windows.yml`. Si subes el contenido de esta carpeta a un repositorio de GitHub:
1. Abre la pestaña Actions.
2. Selecciona "Build Windows EXE".
3. Pulsa "Run workflow".
4. Cuando termine, descarga el artefacto `RespaldoMultimedia-Windows`.
Esto compila el EXE en un entorno Windows de GitHub Actions; no necesitas tener Windows instalado en tu propio equipo.
