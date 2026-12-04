"""Ichi Coffee en la red local: HTTPS + página de instalación para celulares y computadoras.

Una PWA solo se puede instalar (y su service worker solo funciona) si la página se abre por HTTPS.
En la red de la casa o la escuela no hay un certificado "de verdad", así que aquí creamos uno propio:

  certificados/ca.crt / ca.cer   Autoridad certificadora de Ichi Coffee. Se instala UNA vez en cada
                                 dispositivo para que confíe en el sistema (Android, iPhone, Windows, Mac).
  certificados/ca.key            Llave privada de esa autoridad. NO la compartas.
  certificados/servidor.*        Certificado de este servidor con las IP de la red. Se vuelve a crear
                                 solo si cambia la IP de la computadora (la CA no cambia).

También levanta una página sencilla por HTTP (puerto 5001) desde donde los dispositivos descargan
el certificado y ven los pasos para instalar la app. Ejecutar solo:  python red.py
"""
import html
import ipaddress
import os
import socket
import threading
from datetime import datetime, timedelta, timezone

CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'certificados')
CA_CRT, CA_CER, CA_KEY = (os.path.join(CARPETA, n) for n in ('ca.crt', 'ca.cer', 'ca.key'))
SRV_CRT, SRV_KEY = os.path.join(CARPETA, 'servidor.crt'), os.path.join(CARPETA, 'servidor.key')


# ------------------------------------------------------------------ direcciones IP
def ips_locales():
    """IP de esta computadora en la red local. La primera es la que usa para salir a internet."""
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))                     # no envía nada, solo elige la tarjeta de red
        ips.append(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
            if ip not in ips:
                ips.append(ip)
    except OSError:
        pass
    privadas = [ip for ip in ips if ipaddress.ip_address(ip).is_private and not ip.startswith('127.')]
    return privadas


# ------------------------------------------------------------------ certificados
def _leer(ruta):
    with open(ruta, 'rb') as f:
        return f.read()


def asegurar_certificados(ips=None):
    """Crea (si hace falta) la CA y el certificado del servidor. Regresa (crt, key) del servidor."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    os.makedirs(CARPETA, exist_ok=True)
    ahora = datetime.now(timezone.utc)
    ips = ips if ips is not None else ips_locales()
    nombre_pc = socket.gethostname()

    # 1) Autoridad certificadora (10 años). Si ya existe se reutiliza: los dispositivos no repiten nada.
    if not (os.path.exists(CA_CRT) and os.path.exists(CA_KEY)):
        llave_ca = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        sujeto = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, f'Ichi Coffee CA local ({nombre_pc})'),
                            x509.NameAttribute(NameOID.ORGANIZATION_NAME, 'Ichi Coffee')])
        ca = (x509.CertificateBuilder().subject_name(sujeto).issuer_name(sujeto)
              .public_key(llave_ca.public_key()).serial_number(x509.random_serial_number())
              .not_valid_before(ahora - timedelta(days=1)).not_valid_after(ahora + timedelta(days=3650))
              .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
              .add_extension(x509.KeyUsage(digital_signature=True, key_cert_sign=True, crl_sign=True,
                                           content_commitment=False, key_encipherment=False, data_encipherment=False,
                                           key_agreement=False, encipher_only=False, decipher_only=False), critical=True)
              .add_extension(x509.SubjectKeyIdentifier.from_public_key(llave_ca.public_key()), critical=False)
              .sign(llave_ca, hashes.SHA256()))
        with open(CA_KEY, 'wb') as f:
            f.write(llave_ca.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL,
                                           serialization.NoEncryption()))
        with open(CA_CRT, 'wb') as f:
            f.write(ca.public_bytes(serialization.Encoding.PEM))
        with open(CA_CER, 'wb') as f:
            f.write(ca.public_bytes(serialization.Encoding.DER))
        for viejo in (SRV_CRT, SRV_KEY):            # un servidor firmado por otra CA ya no sirve
            if os.path.exists(viejo):
                os.remove(viejo)
    ca = x509.load_pem_x509_certificate(_leer(CA_CRT))
    llave_ca = serialization.load_pem_private_key(_leer(CA_KEY), password=None)
    if not os.path.exists(CA_CER):
        with open(CA_CER, 'wb') as f:
            f.write(ca.public_bytes(serialization.Encoding.DER))

    # 2) Certificado del servidor: se renueva si falta, está por vencer o la IP cambió.
    necesarias = {'127.0.0.1', *ips}
    renovar = not (os.path.exists(SRV_CRT) and os.path.exists(SRV_KEY))
    if not renovar:
        actual = x509.load_pem_x509_certificate(_leer(SRV_CRT))
        try:
            san = actual.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
            cubiertas = {str(i) for i in san.get_values_for_type(x509.IPAddress)}
        except x509.ExtensionNotFound:
            cubiertas = set()
        renovar = (not necesarias <= cubiertas or actual.not_valid_after_utc < ahora + timedelta(days=30)
                   or actual.issuer != ca.subject)
    if renovar:
        llave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        nombres = [x509.DNSName('localhost'), x509.DNSName(nombre_pc), x509.DNSName(f'{nombre_pc}.local')]
        nombres += [x509.IPAddress(ipaddress.ip_address(ip)) for ip in sorted(necesarias)]
        cert = (x509.CertificateBuilder()
                .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'Ichi Coffee'),
                                         x509.NameAttribute(NameOID.ORGANIZATION_NAME, 'Ichi Coffee')]))
                .issuer_name(ca.subject).public_key(llave.public_key()).serial_number(x509.random_serial_number())
                .not_valid_before(ahora - timedelta(days=1)).not_valid_after(ahora + timedelta(days=397))
                .add_extension(x509.SubjectAlternativeName(nombres), critical=False)
                .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
                .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
                .add_extension(x509.KeyUsage(digital_signature=True, key_encipherment=True, content_commitment=False,
                                             data_encipherment=False, key_agreement=False, key_cert_sign=False,
                                             crl_sign=False, encipher_only=False, decipher_only=False), critical=True)
                .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(llave_ca.public_key()), critical=False)
                .sign(llave_ca, hashes.SHA256()))
        with open(SRV_KEY, 'wb') as f:
            f.write(llave.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL,
                                        serialization.NoEncryption()))
        with open(SRV_CRT, 'wb') as f:
            f.write(cert.public_bytes(serialization.Encoding.PEM))
        print(f"  Certificado HTTPS creado para: localhost, {', '.join(sorted(necesarias))}")
    return SRV_CRT, SRV_KEY


# ------------------------------------------------------------------ página de instalación (HTTP)
def _qr_svg(texto):
    import qrcode
    import qrcode.image.svg
    img = qrcode.make(texto, image_factory=qrcode.image.svg.SvgPathImage, box_size=9, border=2)
    return img.to_string(encoding='unicode')


def _pagina(ip, puerto_app, puerto_info, otras_ips):
    app_url = f'https://{ip}:{puerto_app}'
    info_url = f'http://{ip}:{puerto_info}'
    otras = ''.join(f'<li><code>https://{html.escape(o)}:{puerto_app}</code></li>' for o in otras_ips)
    return f'''<!doctype html><html lang="es-MX"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Instalar Ichi Coffee</title>
<style>
:root{{--acento:#D9381E;--tinta:#1C1C1E;--rosa:#F1E8DC;--crema:#F7F5F0;--salvia:#EEF3EA;--texto:#4A4540}}
*{{box-sizing:border-box}} body{{margin:0;font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;background:var(--crema);color:var(--texto)}}
main{{max-width:760px;margin:0 auto;padding:28px 20px 60px}} h1,h2{{font-family:Georgia,serif;color:var(--tinta);font-weight:500}}
h1{{font-size:2rem;margin:.2em 0}} h2{{font-size:1.35rem;margin:1.6em 0 .4em}}
.marca{{font-family:Georgia,serif;font-style:italic;color:var(--acento);font-size:1.2rem}}
.tarjeta{{background:#fff;border:1px solid #E6DED2;border-radius:14px;padding:18px;margin-top:14px}}
.qr{{display:flex;gap:20px;align-items:center;flex-wrap:wrap}} .qr svg{{width:180px;height:180px}}
.btn{{display:inline-block;background:var(--acento);color:#fff;text-decoration:none;padding:12px 18px;border-radius:10px;font-weight:600;margin:6px 8px 6px 0}}
.btn.sec{{background:#fff;color:var(--tinta);border:1px solid #D4C8B8}}
ol{{padding-left:1.25em}} li{{margin:.35em 0}} code{{background:#F1EBE2;padding:2px 6px;border-radius:6px;font-size:.95em;word-break:break-all}}
.nota{{background:var(--salvia);border-radius:10px;padding:12px 14px;color:#4E6B3D;font-size:.95rem}}
details{{background:#fff;border:1px solid #E6DED2;border-radius:12px;padding:12px 16px;margin-top:10px}} summary{{cursor:pointer;font-weight:600;color:var(--tinta)}}
</style></head><body><main>
<p class="marca">Ichi Coffee</p>
<h1>Instala la app en este dispositivo</h1>
<p>Son dos pasos: confiar en el certificado de Ichi Coffee (una sola vez por dispositivo) y abrir la app para instalarla.
El dispositivo debe estar conectado a la misma red wifi que la computadora del servidor.</p>

<div class="tarjeta qr">{_qr_svg(info_url)}
<div><p><b>¿Estás en la computadora?</b> Escanea este código con la cámara del celular para abrir esta misma página.</p>
<p><code>{info_url}</code></p></div></div>

<h2>Paso 1. Descarga el certificado</h2>
<a class="btn" href="/certificado.crt">Descargar certificado</a>
<a class="btn sec" href="/certificado.cer">Versión .cer (iPhone y Windows)</a>

<details open><summary>Android</summary><ol>
<li>Toca <b>Descargar certificado</b>.</li>
<li>Abre <b>Ajustes</b> y busca <b>«Certificado»</b> (suele estar en Seguridad, Más ajustes de seguridad, Encriptación y credenciales).</li>
<li>Elige <b>Instalar un certificado</b>, luego <b>Certificado de CA</b>, confirma con <b>Instalar de todas formas</b> y elige el archivo <code>certificado.crt</code> de Descargas.</li>
</ol></details>
<details><summary>iPhone o iPad</summary><ol>
<li>Abre esta página en <b>Safari</b> y toca <b>Versión .cer</b>. Acepta descargar el perfil.</li>
<li>Ve a <b>Ajustes</b>, toca <b>Perfil descargado</b> arriba del todo e <b>Instala</b>.</li>
<li>Ve a <b>Ajustes, General, Información, Ajustes de confianza de certificados</b> y activa <b>Ichi Coffee CA local</b>.</li>
</ol></details>
<details><summary>Otra computadora con Windows</summary><ol>
<li>Descarga la <b>Versión .cer</b> y ábrela con doble clic. Da <b>Instalar certificado</b>.</li>
<li>Elige <b>Usuario actual</b>, luego <b>Colocar todos los certificados en el siguiente almacén</b>, <b>Examinar</b> y <b>Entidades de certificación raíz de confianza</b>. Acepta el aviso de seguridad.</li>
<li>Cierra y vuelve a abrir el navegador.</li>
</ol></details>
<details><summary>Mac</summary><ol>
<li>Descarga el certificado y ábrelo: se agrega al Llavero.</li>
<li>En <b>Acceso a Llaveros</b>, abre <b>Ichi Coffee CA local</b>, sección <b>Confiar</b>, y elige <b>Confiar siempre</b>.</li>
</ol></details>

<h2>Paso 2. Abre e instala la app</h2>
<a class="btn" href="{app_url}">Abrir Ichi Coffee</a>
<p><code>{app_url}</code></p>
<ul>
<li><b>Android (Chrome):</b> toca <b>Instalar app</b> en el menú de la página, o en el menú ⋮ del navegador.</li>
<li><b>iPhone (Safari):</b> toca el botón <b>Compartir</b> y luego <b>Agregar a pantalla de inicio</b>.</li>
<li><b>Computadora (Chrome o Edge):</b> da clic en el ícono de instalar en la barra de direcciones, o en <b>Instalar app</b> dentro de la página.</li>
</ul>
<p class="nota">Si el navegador dice que la conexión no es privada, el certificado aún no está instalado o activado: repite el paso 1 y vuelve a abrir el navegador.</p>
{f'<p style="font-size:.9rem">Si esa dirección no abre, prueba con: </p><ul>{otras}</ul>' if otras else ''}
</main></body></html>'''


def iniciar_pagina_instalacion(puerto_app, puerto_info):
    """Servidor HTTP mínimo (sin datos del sistema) para descargar el certificado y ver instrucciones."""
    from werkzeug.serving import make_server
    from werkzeug.wrappers import Request, Response

    @Request.application
    def app(peticion):
        if peticion.path == '/certificado.crt':
            return Response(_leer(CA_CRT), mimetype='application/x-x509-ca-cert',
                            headers={'Content-Disposition': 'attachment; filename="ichi-coffee-certificado.crt"'})
        if peticion.path == '/certificado.cer':
            return Response(_leer(CA_CER), mimetype='application/x-x509-ca-cert',
                            headers={'Content-Disposition': 'attachment; filename="ichi-coffee-certificado.cer"'})
        ips = ips_locales() or ['127.0.0.1']
        anfitrion = peticion.host.split(':')[0]
        ip = anfitrion if anfitrion in ips else ips[0]
        return Response(_pagina(ip, puerto_app, puerto_info, [o for o in ips if o != ip]), mimetype='text/html')

    try:
        servidor = make_server('0.0.0.0', puerto_info, app, threaded=True)
    except OSError as e:
        print(f'  [aviso] No se pudo abrir la página de instalación en el puerto {puerto_info}: {e}')
        return None
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    return servidor


if __name__ == '__main__':
    ips = ips_locales()
    asegurar_certificados(ips)
    print('Certificados listos en', CARPETA)
    print('IP de esta computadora en la red:', ', '.join(ips) or 'sin red')
