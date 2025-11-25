from flask import Blueprint, request, jsonify, send_file
from app.models.scan import Scan
from app.reports.generator import ReportGenerator
import os
import tempfile

reports_bp = Blueprint('reports', __name__)

@reports_bp.route('/generate/<scan_id>', methods=['POST'])
def generate_report(scan_id):
    """Generate a vulnerability report for a completed scan"""
    try:
        scan = Scan.query.get(scan_id)
        
        if not scan:
            return jsonify({'error': 'Scan not found'}), 404
        
        if scan.status != 'completed':
            return jsonify({'error': 'Scan not completed yet'}), 400
        
        data = request.get_json() or {}
        report_format = data.get('format', 'html')  # html, pdf, json, csv
        include_details = data.get('include_details', True)
        
        if report_format not in ['html', 'pdf', 'json', 'csv']:
            return jsonify({'error': 'Invalid report format'}), 400
        
        # Generate report
        report_generator = ReportGenerator(scan)
        
        if report_format == 'html':
            report_content = report_generator.generate_html_report(include_details)
            mimetype = 'text/html'
        elif report_format == 'pdf':
            report_content = report_generator.generate_pdf_report(include_details)
            mimetype = 'application/pdf'
        elif report_format == 'json':
            report_content = report_generator.generate_json_report(include_details)
            mimetype = 'application/json'
        elif report_format == 'csv':
            report_content = report_generator.generate_csv_report()
            mimetype = 'text/csv'
        
        # Save to temporary file and return
        with tempfile.NamedTemporaryFile(mode='w+b', delete=False, suffix=f'.{report_format}') as tmp_file:
            if isinstance(report_content, str):
                tmp_file.write(report_content.encode('utf-8'))
            else:
                tmp_file.write(report_content)
            
            tmp_file_path = tmp_file.name
        
        filename = f"vulnerability_report_{scan_id}.{report_format}"
        
        return send_file(
            tmp_file_path,
            as_attachment=True,
            download_name=filename,
            mimetype=mimetype
        )
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@reports_bp.route('/summary/<scan_id>', methods=['GET'])
def get_report_summary(scan_id):
    """Get a summary of scan results for quick overview"""
    try:
        scan = Scan.query.get(scan_id)
        
        if not scan:
            return jsonify({'error': 'Scan not found'}), 404
        
        if scan.status != 'completed':
            return jsonify({'error': 'Scan not completed yet'}), 400
        
        vulnerabilities = scan.vulnerabilities
        
        # Generate summary statistics
        summary = {
            'scan_info': {
                'scan_id': scan.id,
                'target_url': scan.target_url,
                'scan_type': scan.scan_type,
                'started_at': scan.created_at.isoformat(),
                'completed_at': scan.completed_at.isoformat(),
                'duration': str(scan.completed_at - scan.created_at) if scan.completed_at else None
            },
            'vulnerability_count': {
                'total': vulnerabilities.count(),
                'critical': vulnerabilities.filter_by(severity='CRITICAL').count(),
                'high': vulnerabilities.filter_by(severity='HIGH').count(),
                'medium': vulnerabilities.filter_by(severity='MEDIUM').count(),
                'low': vulnerabilities.filter_by(severity='LOW').count()
            },
            'vulnerability_types': {},
            'most_critical': []
        }
        
        # Count by vulnerability type
        for vuln in vulnerabilities:
            vuln_type = vuln.vulnerability_type
            if vuln_type not in summary['vulnerability_types']:
                summary['vulnerability_types'][vuln_type] = 0
            summary['vulnerability_types'][vuln_type] += 1
        
        # Get most critical vulnerabilities
        critical_vulns = [v for v in vulnerabilities if v.severity in ['CRITICAL', 'HIGH']]
        critical_vulns.sort(key=lambda x: ['CRITICAL', 'HIGH'].index(x.severity))
        
        for vuln in critical_vulns[:5]:  # Top 5 most critical
            summary['most_critical'].append({
                'type': vuln.vulnerability_type,
                'severity': vuln.severity,
                'url': vuln.url,
                'description': vuln.description
            })
        
        return jsonify(summary), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@reports_bp.route('/compare', methods=['POST'])
def compare_scans():
    """Compare results from multiple scans"""
    try:
        data = request.get_json()
        
        if not data or 'scan_ids' not in data:
            return jsonify({'error': 'scan_ids array is required'}), 400
        
        scan_ids = data['scan_ids']
        
        if len(scan_ids) < 2:
            return jsonify({'error': 'At least 2 scan IDs required for comparison'}), 400
        
        scans = []
        for scan_id in scan_ids:
            scan = Scan.query.get(scan_id)
            if not scan:
                return jsonify({'error': f'Scan {scan_id} not found'}), 404
            if scan.status != 'completed':
                return jsonify({'error': f'Scan {scan_id} not completed'}), 400
            scans.append(scan)
        
        comparison = {
            'scans': [],
            'common_vulnerabilities': [],
            'unique_vulnerabilities': {},
            'trends': {}
        }
        
        # Add scan info
        for scan in scans:
            comparison['scans'].append({
                'scan_id': scan.id,
                'target_url': scan.target_url,
                'completed_at': scan.completed_at.isoformat(),
                'total_vulnerabilities': len(scan.vulnerabilities)
            })
        
        # Find common and unique vulnerabilities
        all_vuln_types = set()
        scan_vulns = {}
        
        for scan in scans:
            scan_vulns[scan.id] = {}
            for vuln in scan.vulnerabilities:
                vuln_type = vuln.vulnerability_type
                all_vuln_types.add(vuln_type)
                if vuln_type not in scan_vulns[scan.id]:
                    scan_vulns[scan.id][vuln_type] = 0
                scan_vulns[scan.id][vuln_type] += 1
        
        # Find common vulnerabilities (present in all scans)
        for vuln_type in all_vuln_types:
            if all(vuln_type in scan_vulns[scan.id] for scan in scans):
                comparison['common_vulnerabilities'].append(vuln_type)
        
        # Find unique vulnerabilities for each scan
        for scan in scans:
            unique_vulns = []
            for vuln_type in scan_vulns[scan.id]:
                if vuln_type not in comparison['common_vulnerabilities']:
                    unique_vulns.append(vuln_type)
            comparison['unique_vulnerabilities'][scan.id] = unique_vulns
        
        return jsonify(comparison), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500