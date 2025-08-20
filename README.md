# Portal de Arquivos — Caxias Saúde

Sistema web simples para upload/download/remoção de arquivos, protegido por senha única (`SMS98`).

## Rodando localmente
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env  # opcional, edite SECRET_KEY/PORTAL_PASSWORD
python app.py
# http://localhost:5000
```

## Deploy (Render/Railway/Heroku-like)
- Build: `pip install -r requirements.txt`
- Start: `gunicorn --bind 0.0.0.0:$PORT app:app`
- Variáveis: `SECRET_KEY`, `PORTAL_PASSWORD`, `MAX_CONTENT_LENGTH_MB`, `ALLOWED_EXTENSIONS`
- Crie um **Volume** e monte em `/app/uploads` ou similar para persistir arquivos.
