from flask import Blueprint, request, jsonify
from app.models.scan import Scan
from app import db
import uuid

scanner_bp = Blueprint('scanner', __name__)

@scanner_bp.route('/start', methods=['POST'])
def start_scan():
    """Start a new vulnerability scan"""
    try:
        data = request.get_json()
        
        if not data or 'target_url' not in data:
            return jsonify({'error': 'target_url is required'}), 400
        
        target_url = data['target_url']
        scan_type = data.get('scan_type', 'comprehensive')  # owasp, custom, comprehensive
        
        # Validate URL format
        if not target_url.startswith(('http://', 'https://')):
            return jsonify({'error': 'Invalid URL format. Must start with http:// or https://'}), 400
        
        # Create scan record
        scan_id = str(uuid.uuid4())
        scan = Scan(
            id=scan_id,
            target_url=target_url,
            scan_type=scan_type,
            status='pending'
        )
        
        db.session.add(scan)
        db.session.commit()
        
        # Import task function
        from app.tasks import start_scan_task
        
        # Start background scan task
        task = start_scan_task.delay(scan_id, target_url, scan_type)
        
        # Update scan with task ID
        scan.task_id = task.id
        db.session.commit()
        
        return jsonify({
            'scan_id': scan_id,
            'task_id': task.id,
            'status': 'started',
            'message': f'Scan started for {target_url}'
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@scanner_bp.route('/status/<scan_id>', methods=['GET'])
def get_scan_status(scan_id):
    """Get scan status and progress"""
    try:
        scan = Scan.query.get(scan_id)
        
        if not scan:
            return jsonify({'error': 'Scan not found'}), 404
        
        response = {
            'scan_id': scan.id,
            'target_url': scan.target_url,
            'scan_type': scan.scan_type,
            'status': scan.status,
            'created_at': scan.created_at.isoformat(),
            'completed_at': scan.completed_at.isoformat() if scan.completed_at else None,
            'vulnerabilities_count': scan.vulnerabilities.count() if scan.vulnerabilities else 0
        }
        
        return jsonify(response), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@scanner_bp.route('/results/<scan_id>', methods=['GET'])
def get_scan_results(scan_id):
    """Get detailed scan results"""
    try:
        scan = Scan.query.get(scan_id)
        
        if not scan:
            return jsonify({'error': 'Scan not found'}), 404
        
        if scan.status != 'completed':
            return jsonify({'error': 'Scan not completed yet'}), 400
        
        vulnerabilities = []
        for vuln in scan.vulnerabilities:
            vulnerabilities.append({
                'id': vuln.id,
                'type': vuln.vulnerability_type,
                'severity': vuln.severity,
                'url': vuln.url,
                'payload': vuln.payload,
                'description': vuln.description,
                'found_at': vuln.found_at.isoformat()
            })
        
        response = {
            'scan_id': scan.id,
            'target_url': scan.target_url,
            'scan_type': scan.scan_type,
            'status': scan.status,
            'vulnerabilities': vulnerabilities,
            'summary': {
                'total': len(vulnerabilities),
                'critical': len([v for v in vulnerabilities if v['severity'] == 'CRITICAL']),
                'high': len([v for v in vulnerabilities if v['severity'] == 'HIGH']),
                'medium': len([v for v in vulnerabilities if v['severity'] == 'MEDIUM']),
                'low': len([v for v in vulnerabilities if v['severity'] == 'LOW'])
            }
        }
        
        return jsonify(response), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@scanner_bp.route('/list', methods=['GET'])
def list_scans():
    """List all scans with pagination"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        status_filter = request.args.get('status')
        
        query = Scan.query
        
        if status_filter:
            query = query.filter(Scan.status == status_filter)
        
        scans = query.order_by(Scan.created_at.desc()).paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        scan_list = []
        for scan in scans.items:
            scan_list.append({
                'scan_id': scan.id,
                'target_url': scan.target_url,
                'scan_type': scan.scan_type,
                'status': scan.status,
                'created_at': scan.created_at.isoformat(),
                'vulnerabilities_count': scan.vulnerabilities.count() if scan.vulnerabilities else 0
            })
        
        response = {
            'scans': scan_list,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': scans.total,
                'pages': scans.pages,
                'has_next': scans.has_next,
                'has_prev': scans.has_prev
            }
        }
        
        return jsonify(response), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@scanner_bp.route('/delete/<scan_id>', methods=['DELETE'])
def delete_scan(scan_id):
    """Delete a scan and its results"""
    try:
        scan = Scan.query.get(scan_id)
        
        if not scan:
            return jsonify({'error': 'Scan not found'}), 404
        
        # Delete associated vulnerabilities first (cascade should handle this)
        db.session.delete(scan)
        db.session.commit()
        
        return jsonify({'message': 'Scan deleted successfully'}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500