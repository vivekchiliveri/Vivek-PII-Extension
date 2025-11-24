"""
PII Shield v4.0 - Flask API Server
Updated to work with AdvancedModelHandler and session-based restoration
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import sys
import os

# Ensure imports work
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

app = Flask(__name__)
CORS(app)

# Global model handler
model_handler = None


def initialize_model():
    """Initialize the model handler"""
    global model_handler
    try:
        # Try AdvancedModelHandler first, fallback to ModelHandler
        try:
            from model_handler import AdvancedModelHandler
            model_handler = AdvancedModelHandler()
            print("[API] ✓ Using AdvancedModelHandler")
        except (ImportError, AttributeError):
            from model_handler import ModelHandler
            model_handler = ModelHandler()
            print("[API] ✓ Using ModelHandler")

        print("[API] Loading model...")
        model_handler.load_model("urchade/gliner_small-v2.1")
        print("[API] ✓ Model loaded successfully")
        return True

    except Exception as e:
        print(f"[API] ✗ Error loading model: {e}")
        import traceback
        traceback.print_exc()
        return False


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'ok',
        'message': 'API is online',
        'model_loaded': model_handler is not None and model_handler.is_loaded,
        'version': '4.0'
    }), 200


@app.route('/api/detect-pii', methods=['POST', 'OPTIONS'])
def detect_pii():
    """
    Main PII detection endpoint

    Request body:
    {
        "text": "string to analyze",
        "action": "detect" or "anonymize",
        "create_session": true/false (for anonymize action)
    }
    """
    if request.method == 'OPTIONS':
        return '', 204

    try:
        data = request.get_json()

        # Validate input
        if not data or 'text' not in data:
            return jsonify({
                'status': 'error',
                'error': 'Missing required field: text'
            }), 400

        text = data.get('text', '').strip()
        action = data.get('action', 'detect')
        create_session = data.get('create_session', False)

        if not text:
            return jsonify({
                'status': 'error',
                'error': 'Text cannot be empty'
            }), 400

        if len(text) > 50000:
            return jsonify({
                'status': 'error',
                'error': 'Text too long (max 50k characters)'
            }), 400

        if not model_handler or not model_handler.is_loaded:
            return jsonify({
                'status': 'error',
                'error': 'Model not loaded. Please restart the API server.'
            }), 503

        # Process PII using the new process_pii method
        print(f"\n[API] Processing: {len(text)} characters, action: {action}")

        # Check if model has process_pii method (AdvancedModelHandler)
        if hasattr(model_handler, 'process_pii'):
            result = model_handler.process_pii(text, action=action, create_session=create_session)
        else:
            # Fallback for old ModelHandler
            entities = model_handler.detect_pii(text)
            result = {
                'status': 'success',
                'entities': entities,
                'entity_count': len(entities)
            }

            if action == 'anonymize':
                anonymized_text, replacement_map = model_handler.anonymize_text(text, entities)
                result['anonymized_text'] = anonymized_text
                result['replacement_map'] = replacement_map

        print(f"[API] ✓ Success: {result.get('entity_count', 0)} entities")
        return jsonify(result), 200

    except Exception as e:
        print(f"[API] ✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500


@app.route('/api/restore', methods=['POST', 'OPTIONS'])
def restore_pii():
    """
    Restore PII from anonymized text using session

    Request body:
    {
        "text": "anonymized text",
        "session_id": "session identifier"
    }
    """
    if request.method == 'OPTIONS':
        return '', 204

    try:
        data = request.get_json()

        if not data or 'text' not in data or 'session_id' not in data:
            return jsonify({
                'status': 'error',
                'error': 'Missing required fields: text and session_id'
            }), 400

        text = data.get('text', '').strip()
        session_id = data.get('session_id', '').strip()

        if not text or not session_id:
            return jsonify({
                'status': 'error',
                'error': 'Text and session_id cannot be empty'
            }), 400

        if not model_handler:
            return jsonify({
                'status': 'error',
                'error': 'Model not loaded'
            }), 503

        if not hasattr(model_handler, 'restore_from_session'):
            return jsonify({
                'status': 'error',
                'error': 'Restoration not supported by this model handler'
            }), 501

        restored_text, stats = model_handler.restore_from_session(session_id, text)
        return jsonify({
            'status': 'success',
            'restored_text': restored_text,
            'statistics': stats
        }), 200

    except Exception as e:
        print(f"[API] ✗ Restore error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500


@app.route('/api/restore-llm', methods=['POST', 'OPTIONS'])
def restore_llm():
    """
    Smart restore for LLM-generated output
    Handles case variations, modified content, multiple occurrences

    Request body:
    {
        "session_id": "session identifier",
        "llm_output": "text from LLM with placeholders"
    }
    """
    if request.method == 'OPTIONS':
        return '', 204

    try:
        data = request.get_json()

        if not data:
            return jsonify({
                'status': 'error',
                'error': 'Missing request body'
            }), 400

        session_id = data.get('session_id', '').strip()
        llm_output = data.get('llm_output', '').strip()

        if not session_id or not llm_output:
            return jsonify({
                'status': 'error',
                'error': 'Both session_id and llm_output are required'
            }), 400

        if not model_handler:
            return jsonify({
                'status': 'error',
                'error': 'Model not loaded'
            }), 503

        if not hasattr(model_handler, 'restore_llm_output_from_session'):
            return jsonify({
                'status': 'error',
                'error': 'LLM restoration not supported'
            }), 501

        print(f"\n[API] LLM Restore: session={session_id[:8]}..., text={len(llm_output)} chars")

        restored_text, stats = model_handler.restore_llm_output_from_session(session_id, llm_output)

        print(f"[API] ✓ LLM Restore: {stats.get('restored', 0)}/{stats.get('total', 0)} placeholders")

        return jsonify({
            'status': 'success',
            'restored_text': restored_text,
            'statistics': stats
        }), 200

    except ValueError as e:
        print(f"[API] ✗ LLM Restore error: {e}")
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 404

    except Exception as e:
        print(f"[API] ✗ LLM Restore error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500


@app.route('/api/sessions', methods=['GET'])
def list_sessions():
    """List all active sessions"""
    try:
        if not hasattr(model_handler, 'list_sessions'):
            return jsonify({
                'status': 'error',
                'error': 'Session management not supported'
            }), 501

        sessions = model_handler.list_sessions()

        return jsonify({
            'status': 'success',
            'sessions': sessions,
            'count': len(sessions)
        }), 200

    except Exception as e:
        print(f"[API] ✗ Sessions error: {e}")
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500


@app.route('/api/status', methods=['GET'])
def status():
    """Get application status"""
    return jsonify({
        'status': 'success',
        'model_loaded': model_handler is not None and model_handler.is_loaded,
        'model_name': getattr(model_handler, 'current_model_name', None),
        'device': getattr(model_handler, 'device', None),
        'handler_type': type(model_handler).__name__ if model_handler else None
    }), 200


@app.route('/api/info', methods=['GET'])
def info():
    """Get API information"""
    return jsonify({
        'name': 'PII Shield v4.0',
        'version': '4.0.0',
        'description': 'Advanced PII detection with session-based restoration',
        'features': [
            'AI-powered detection using GLiNER',
            'Enhanced regex pattern matching',
            'Context-aware detection',
            'Session-based anonymization',
            'Smart restoration (handles modified text)',
            'Support for 30+ PII types',
            'Multi-layer detection (AI + Regex + Context)'
        ],
        'pii_types': [
            'person', 'email', 'phone', 'address', 'ssn',
            'credit card', 'bank account', 'ifsc code',
            'routing number', 'passport', 'aadhaar', 'pan',
            'voter id', 'driving license', 'date of birth',
            'ip address', 'url', 'username', 'organization'
        ],
        'endpoints': {
            '/api/health': 'Health check',
            '/api/detect-pii': 'Detect and/or anonymize PII',
            '/api/restore': 'Restore PII from session',
            '/api/restore-llm': 'Smart restore for LLM output (handles case variations)',
            '/api/sessions': 'List active sessions',
            '/api/status': 'Get model status',
            '/api/info': 'API information'
        }
    }), 200


def run_api_server(host='127.0.0.1', port=5000, debug=False):
    """Run the Flask API server"""
    print(f"\n[API] Starting server on {host}:{port}")
    print("[API] Press Ctrl+C to stop\n")
    app.run(host=host, port=port, debug=debug, threaded=True)


if __name__ == '__main__':
    initialize_model()
    run_api_server(debug=False)
