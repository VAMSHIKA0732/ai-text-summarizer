"""
AI-Powered Text Summarizer - Flask Backend
Main application entry point
"""

from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
import os
import logging
from datetime import datetime

# Import custom modules
from summarizer import TextSummarizer
from document_handler import DocumentHandler
from database import Database

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(
    __name__,
    template_folder='../templates',
    static_folder='../static'
)
CORS(app)

# Configuration
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
DATABASE_PATH = os.path.join(BASE_DIR, 'database', 'summaries.db')
ALLOWED_EXTENSIONS = {'pdf', 'docx', 'txt'}
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# Initialize components
summarizer = TextSummarizer()
doc_handler = DocumentHandler(UPLOAD_FOLDER)
db = Database(DATABASE_PATH)

def allowed_file(filename):
    """Check if the file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ─────────────────────────── Frontend Routes ────────────────────────────────

@app.route('/')
def index():
    """Serve the main application page."""
    return render_template('index.html')


# ─────────────────────────── API Routes ─────────────────────────────────────

@app.route('/api/summarize/text', methods=['POST'])
def summarize_text():
    """
    API endpoint to summarize plain text.
    Expected JSON body:
      { "text": "...", "length": "short|medium|long" }
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No JSON data provided'}), 400

        text = data.get('text', '').strip()
        length = data.get('length', 'medium').lower()

        if not text:
            return jsonify({'error': 'Text is required'}), 400

        if len(text.split()) < 30:
            return jsonify({'error': 'Text is too short. Please provide at least 30 words for meaningful summarization.'}), 400

        if length not in ['short', 'medium', 'long']:
            length = 'medium'

        logger.info(f"Summarizing text | length={length} | words={len(text.split())}")

        result = summarizer.summarize(text, length)

        # Save to history
        db.save_summary(
            source_type='text',
            original_text=text,
            summary=result['summary'],
            original_words=result['original_words'],
            summary_words=result['summary_words'],
            reduction_percent=result['reduction_percent'],
            length_option=length
        )

        return jsonify({
            'success': True,
            'summary': result['summary'],
            'original_words': result['original_words'],
            'summary_words': result['summary_words'],
            'reduction_percent': result['reduction_percent'],
            'length_option': length
        })

    except Exception as e:
        logger.error(f"Error in summarize_text: {str(e)}")
        return jsonify({'error': f'Summarization failed: {str(e)}'}), 500


@app.route('/api/summarize/document', methods=['POST'])
def summarize_document():
    """
    API endpoint to summarize an uploaded document (PDF / DOCX / TXT).
    """
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400

        file = request.files['file']
        length = request.form.get('length', 'medium').lower()

        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        if not allowed_file(file.filename):
            return jsonify({'error': 'Unsupported file type. Please upload PDF, DOCX, or TXT files.'}), 400

        if length not in ['short', 'medium', 'long']:
            length = 'medium'

        # Save and extract text from document
        filename, text = doc_handler.process_file(file)

        if not text or len(text.strip()) < 50:
            return jsonify({'error': 'Could not extract enough text from the document. Please check the file content.'}), 400

        logger.info(f"Summarizing document: {filename} | length={length} | words={len(text.split())}")

        result = summarizer.summarize(text, length)

        # Save to history
        db.save_summary(
            source_type='document',
            original_text=text,
            summary=result['summary'],
            original_words=result['original_words'],
            summary_words=result['summary_words'],
            reduction_percent=result['reduction_percent'],
            length_option=length,
            filename=filename
        )

        return jsonify({
            'success': True,
            'filename': filename,
            'summary': result['summary'],
            'original_words': result['original_words'],
            'summary_words': result['summary_words'],
            'reduction_percent': result['reduction_percent'],
            'length_option': length
        })

    except Exception as e:
        logger.error(f"Error in summarize_document: {str(e)}")
        return jsonify({'error': f'Document processing failed: {str(e)}'}), 500


@app.route('/api/history', methods=['GET'])
def get_history():
    """Return all saved summaries."""
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
        records = db.get_all_summaries(page=page, per_page=per_page)
        total = db.get_summary_count()
        return jsonify({
            'success': True,
            'summaries': records,
            'total': total,
            'page': page,
            'per_page': per_page
        })
    except Exception as e:
        logger.error(f"Error in get_history: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/history/<int:summary_id>', methods=['DELETE'])
def delete_summary(summary_id):
    """Delete a summary by ID."""
    try:
        deleted = db.delete_summary(summary_id)
        if deleted:
            return jsonify({'success': True, 'message': 'Summary deleted successfully'})
        return jsonify({'error': 'Summary not found'}), 404
    except Exception as e:
        logger.error(f"Error in delete_summary: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/history', methods=['DELETE'])
def clear_history():
    """Clear all summary history."""
    try:
        db.clear_all_summaries()
        return jsonify({'success': True, 'message': 'History cleared successfully'})
    except Exception as e:
        logger.error(f"Error in clear_history: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'model_loaded': summarizer.model_loaded,
        'timestamp': datetime.now().isoformat()
    })


if __name__ == '__main__':
    import os as _os
    port = int(_os.environ.get('PORT', 5000))
    debug = _os.environ.get('FLASK_ENV', 'development') != 'production'
    logger.info(f"Starting AI Text Summarizer on port {port}...")
    app.run(debug=debug, host='0.0.0.0', port=port)
