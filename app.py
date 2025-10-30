import os
import subprocess
import zipfile
from io import BytesIO
from datetime import datetime, timedelta
from flask import Flask, request, render_template, send_file, jsonify, after_this_request
from pdf2image import convert_from_path
from PIL import Image
from werkzeug.utils import secure_filename
import shutil

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
app.config['ALLOWED_EXTENSIONS'] = {'pdf', 'pptx'}
app.config['MAX_CONTENT_LENGTH'] = 512 * 1024 * 1024  # 512MB
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

EXPORT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "converted_files")
os.makedirs(EXPORT_DIR, exist_ok=True)

def cleanup_old_files(hours: int = 6):
    cutoff = datetime.now() - timedelta(hours=hours)
    # uploads
    for name in os.listdir(app.config['UPLOAD_FOLDER']):
        path = os.path.join(app.config['UPLOAD_FOLDER'], name)
        try:
            if os.path.getmtime(path) < cutoff.timestamp():
                os.remove(path)
        except Exception:
            pass
    # exports
    for name in os.listdir(EXPORT_DIR):
        if not name.lower().endswith(".zip"):
            continue
        path = os.path.join(EXPORT_DIR, name)
        try:
            if os.path.getmtime(path) < cutoff.timestamp():
                os.remove(path)
        except Exception:
            pass

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def convert_pptx_to_pdf(input_path):
    # Usa LibreOffice/soffice para converter PPTX->PDF
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        raise RuntimeError("Conversão de PPTX requer o LibreOffice instalado (comando 'soffice').")
    output_dir = app.config['UPLOAD_FOLDER']
    cmd = [soffice, '--headless', '--convert-to', 'pdf', input_path, '--outdir', output_dir]
    try:
        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Falha ao converter PPTX em PDF com LibreOffice. STDERR: {e.stderr.decode(errors='ignore')}")
    base = os.path.splitext(os.path.basename(input_path))[0]
    pdf_path = os.path.join(output_dir, base + '.pdf')
    if not os.path.exists(pdf_path):
        raise RuntimeError("Conversão PPTX->PDF não gerou o arquivo esperado.")
    return pdf_path

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    cleanup_old_files()
    try:
        if 'file' not in request.files:
            return jsonify({"ok": False, "error": "Nenhum arquivo enviado!"}), 400
        file = request.files['file']
        if file.filename == '':
            return jsonify({"ok": False, "error": "Nenhum arquivo selecionado!"}), 400
        if not allowed_file(file.filename):
            return jsonify({"ok": False, "error": "Arquivo inválido! Envie PDF ou PPTX."}), 400

        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        # Se for PPTX, converte para PDF
        if filename.lower().endswith('.pptx'):
            pdf_path = convert_pptx_to_pdf(filepath)
        else:
            pdf_path = filepath

        # Converte PDF para imagens (necessita Poppler instalado)
        try:
            images = convert_from_path(pdf_path, poppler_path=r"C:\poppler\Library\bin")
        except Exception as e:
            raise RuntimeError("Falha ao converter PDF em imagens. Verifique se o Poppler está instalado. Detalhes: " + str(e))

        # Salva JPGs numerados (pagina_001.jpg, ...)
        jpg_files = []
        for i, image in enumerate(images, start=1):
            jpg_name = f'pagina_{i:03d}.jpg'
            jpg_path = os.path.join(app.config['UPLOAD_FOLDER'], jpg_name)
            image = image.convert('RGB')
            image.save(jpg_path, 'JPEG', quality=92)
            jpg_files.append(jpg_path)

        # Cria ZIP persistente para enviar
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        zip_name = f"imagens_{timestamp}.zip"
        zip_path = os.path.join(EXPORT_DIR, zip_name)
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for jpg in jpg_files:
                zipf.write(jpg, os.path.basename(jpg))

        @after_this_request
        def cleanup(response):
            # Remove arquivos temporários do upload
            try:
                if os.path.exists(pdf_path) and pdf_path != filepath:
                    os.remove(pdf_path)
            except Exception:
                pass
            try:
                if filename.lower().endswith('.pptx') and os.path.exists(filepath):
                    os.remove(filepath)
            except Exception:
                pass
            for jpg in jpg_files:
                try:
                    if os.path.exists(jpg):
                        os.remove(jpg)
                except Exception:
                    pass
            # Remove ZIP após o envio
            try:
                if os.path.exists(zip_path):
                    os.remove(zip_path)
            except Exception:
                pass
            return response

        return send_file(zip_path, as_attachment=True, download_name=zip_name, mimetype='application/zip')

    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
