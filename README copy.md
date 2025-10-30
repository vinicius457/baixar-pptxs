# ConvertLab – PDF/PPTX → JPG (ZIP)

Site em Flask (dark mode futurista) para converter **PDF** ou **PPTX** em imagens **JPG numeradas** e baixar tudo em um **ZIP** automaticamente.

## Como rodar (local)
1. Crie um venv e instale dependências:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Execute:
   ```bash
   python app.py
   ```
3. Acesse em `http://localhost:5000`

## Observações
- **PDF**: funciona imediatamente (usa PyMuPDF).
- **PPTX**: requer **LibreOffice** instalado no servidor/PC (comando `soffice`) para converter o PPTX em PDF e depois renderizar as páginas em JPG.
  - Instale em Ubuntu/Debian: `sudo apt-get install -y libreoffice`
  - Windows: instale o LibreOffice e garanta que `soffice` esteja no PATH.

## Estrutura
```
meu_site_convert/
├── app.py
├── requirements.txt
├── static/
│   └── style.css
└── templates/
    └── index.html
```

## Licença
MIT
