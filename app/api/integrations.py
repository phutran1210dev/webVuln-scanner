from flask import Blueprint, request, jsonify
from app.integrations.hackerone import HackerOneIntegration
from app.integrations.bugcrowd import BugcrowdIntegration
from app.models.scan import Scan

integrations_bp = Blueprint('integrations', __name__)

@integrations_bp.route('/hackerone/submit', methods=['POST'])
def submit_to_hackerone():
    """Submit vulnerability to HackerOne"""
    try:
        data = request.get_json()
        
        required_fields = ['scan_id', 'vulnerability_id', 'program_handle', 'title', 'description']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        scan_id = data['scan_id']
        vuln_id = data['vulnerability_id']
        program_handle = data['program_handle']
        title = data['title']
        description = data['description']
        severity = data.get('severity', 'medium')
        
        # Validate scan and vulnerability exist
        scan = Scan.query.get(scan_id)
        if not scan:
            return jsonify({'error': 'Scan not found'}), 404
        
        vulnerability = None
        for vuln in scan.vulnerabilities:
            if str(vuln.id) == str(vuln_id):
                vulnerability = vuln
                break
        
        if not vulnerability:
            return jsonify({'error': 'Vulnerability not found'}), 404
        
        # Initialize HackerOne integration
        h1_integration = HackerOneIntegration()
        
        # Submit report
        result = h1_integration.submit_report(
            program_handle=program_handle,
            title=title,
            description=description,
            vulnerability_data=vulnerability,
            severity=severity
        )
        
        if result['success']:
            return jsonify({
                'success': True,
                'report_id': result['report_id'],
                'message': 'Report submitted successfully to HackerOne'
            }), 201
        else:
            return jsonify({
                'success': False,
                'error': result['error']
            }), 400
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@integrations_bp.route('/bugcrowd/submit', methods=['POST'])
def submit_to_bugcrowd():
    """Submit vulnerability to Bugcrowd"""
    try:
        data = request.get_json()
        
        required_fields = ['scan_id', 'vulnerability_id', 'program_code', 'title', 'description']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        scan_id = data['scan_id']
        vuln_id = data['vulnerability_id']
        program_code = data['program_code']
        title = data['title']
        description = data['description']
        severity = data.get('severity', 'P3')
        
        # Validate scan and vulnerability exist
        scan = Scan.query.get(scan_id)
        if not scan:
            return jsonify({'error': 'Scan not found'}), 404
        
        vulnerability = None
        for vuln in scan.vulnerabilities:
            if str(vuln.id) == str(vuln_id):
                vulnerability = vuln
                break
        
        if not vulnerability:
            return jsonify({'error': 'Vulnerability not found'}), 404
        
        # Initialize Bugcrowd integration
        bc_integration = BugcrowdIntegration()
        
        # Submit report
        result = bc_integration.submit_report(
            program_code=program_code,
            title=title,
            description=description,
            vulnerability_data=vulnerability,
            severity=severity
        )
        
        if result['success']:
            return jsonify({
                'success': True,
                'submission_id': result['submission_id'],
                'message': 'Report submitted successfully to Bugcrowd'
            }), 201
        else:
            return jsonify({
                'success': False,
                'error': result['error']
            }), 400
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@integrations_bp.route('/programs/hackerone', methods=['GET'])
def list_hackerone_programs():
    """List available HackerOne programs"""
    try:
        h1_integration = HackerOneIntegration()
        programs = h1_integration.list_programs()
        
        if programs['success']:
            return jsonify({
                'success': True,
                'programs': programs['programs']
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': programs['error']
            }), 400
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@integrations_bp.route('/programs/bugcrowd', methods=['GET'])
def list_bugcrowd_programs():
    """List available Bugcrowd programs"""
    try:
        bc_integration = BugcrowdIntegration()
        programs = bc_integration.list_programs()
        
        if programs['success']:
            return jsonify({
                'success': True,
                'programs': programs['programs']
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': programs['error']
            }), 400
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@integrations_bp.route('/status/<platform>/<report_id>', methods=['GET'])
def check_report_status(platform, report_id):
    """Check status of submitted report"""
    try:
        if platform not in ['hackerone', 'bugcrowd']:
            return jsonify({'error': 'Invalid platform. Use hackerone or bugcrowd'}), 400
        
        if platform == 'hackerone':
            integration = HackerOneIntegration()
        else:
            integration = BugcrowdIntegration()
        
        status = integration.get_report_status(report_id)
        
        if status['success']:
            return jsonify({
                'success': True,
                'status': status['status'],
                'details': status.get('details', {})
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': status['error']
            }), 400
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@integrations_bp.route('/template/<vulnerability_type>', methods=['GET'])
def get_report_template(vulnerability_type):
    """Get report template for specific vulnerability type"""
    try:
        templates = {
            'SQL Injection': {
                'title': 'SQL Injection Vulnerability in {url}',
                'description': '''## Summary
A SQL injection vulnerability was discovered in the application that allows an attacker to manipulate database queries.

## Steps to Reproduce
1. Navigate to {url}
2. Inject the following payload: {payload}
3. Observe the application response indicating SQL injection

## Impact
This vulnerability could allow an attacker to:
- Extract sensitive data from the database
- Modify or delete database records
- Potentially gain administrative access to the application

## Recommendation
- Use parameterized queries or prepared statements
- Implement proper input validation and sanitization
- Apply the principle of least privilege for database access''',
                'severity_mapping': {
                    'hackerone': 'high',
                    'bugcrowd': 'P2'
                }
            },
            'Cross-Site Scripting (XSS)': {
                'title': 'Cross-Site Scripting (XSS) Vulnerability in {url}',
                'description': '''## Summary
A cross-site scripting (XSS) vulnerability was found that allows injection of malicious scripts.

## Steps to Reproduce
1. Navigate to {url}
2. Input the following payload: {payload}
3. Observe script execution in the browser

## Impact
This vulnerability could allow an attacker to:
- Steal user session cookies
- Perform actions on behalf of the user
- Deface the website
- Redirect users to malicious sites

## Recommendation
- Implement proper output encoding
- Use Content Security Policy (CSP)
- Validate and sanitize all user inputs''',
                'severity_mapping': {
                    'hackerone': 'medium',
                    'bugcrowd': 'P3'
                }
            },
            # Add more templates as needed
        }
        
        template = templates.get(vulnerability_type)
        
        if template:
            return jsonify({
                'success': True,
                'template': template
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'Template not found for vulnerability type',
                'available_types': list(templates.keys())
            }), 404
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500