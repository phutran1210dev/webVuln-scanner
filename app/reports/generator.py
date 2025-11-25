import json
import csv
from datetime import datetime
from io import StringIO
import logging

logger = logging.getLogger(__name__)

class ReportGenerator:
    """Generate vulnerability reports in various formats"""
    
    def __init__(self, scan):
        self.scan = scan
        self.vulnerabilities = scan.vulnerabilities
    
    def generate_html_report(self, include_details=True):
        """Generate HTML report"""
        try:
            html_template = self._get_html_template()
            
            # Generate vulnerability summary
            summary = self._generate_summary_stats()
            
            # Generate vulnerability table
            vuln_table = self._generate_html_vulnerability_table(include_details)
            
            # Replace placeholders
            html_content = html_template.format(
                scan_id=self.scan.id,
                target_url=self.scan.target_url,
                scan_type=self.scan.scan_type.title(),
                scan_date=self.scan.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                completion_date=self.scan.completed_at.strftime('%Y-%m-%d %H:%M:%S') if self.scan.completed_at else 'N/A',
                total_vulns=summary['total'],
                critical_count=summary['critical'],
                high_count=summary['high'],
                medium_count=summary['medium'],
                low_count=summary['low'],
                vulnerability_table=vuln_table
            )
            
            return html_content
            
        except Exception as e:
            logger.error(f"HTML report generation failed: {str(e)}")
            raise
    
    def generate_pdf_report(self, include_details=True):
        """Generate PDF report (placeholder - would need pdfkit or similar)"""
        # This is a placeholder - in a real implementation you'd use:
        # import pdfkit
        # html_content = self.generate_html_report(include_details)
        # pdf_content = pdfkit.from_string(html_content, False)
        # return pdf_content
        
        return b"PDF generation not implemented - install pdfkit library"
    
    def generate_json_report(self, include_details=True):
        """Generate JSON report"""
        try:
            report_data = {
                'scan_info': {
                    'scan_id': self.scan.id,
                    'target_url': self.scan.target_url,
                    'scan_type': self.scan.scan_type,
                    'status': self.scan.status,
                    'created_at': self.scan.created_at.isoformat(),
                    'completed_at': self.scan.completed_at.isoformat() if self.scan.completed_at else None
                },
                'summary': self._generate_summary_stats(),
                'vulnerabilities': []
            }
            
            for vuln in self.vulnerabilities:
                vuln_data = {
                    'id': vuln.id,
                    'type': vuln.vulnerability_type,
                    'severity': vuln.severity,
                    'url': vuln.url,
                    'description': vuln.description,
                    'found_at': vuln.found_at.isoformat()
                }
                
                if include_details:
                    vuln_data.update({
                        'payload': vuln.payload,
                        'technical_details': vuln.technical_details,
                        'remediation': vuln.remediation
                    })
                
                report_data['vulnerabilities'].append(vuln_data)
            
            return json.dumps(report_data, indent=2)
            
        except Exception as e:
            logger.error(f"JSON report generation failed: {str(e)}")
            raise
    
    def generate_csv_report(self):
        """Generate CSV report"""
        try:
            output = StringIO()
            writer = csv.writer(output)
            
            # Write headers
            headers = [
                'Vulnerability ID',
                'Type',
                'Severity',
                'URL',
                'Payload',
                'Description',
                'Found At'
            ]
            writer.writerow(headers)
            
            # Write vulnerability data
            for vuln in self.vulnerabilities:
                writer.writerow([
                    vuln.id,
                    vuln.vulnerability_type,
                    vuln.severity,
                    vuln.url,
                    vuln.payload or '',
                    vuln.description,
                    vuln.found_at.strftime('%Y-%m-%d %H:%M:%S')
                ])
            
            return output.getvalue()
            
        except Exception as e:
            logger.error(f"CSV report generation failed: {str(e)}")
            raise
    
    def _generate_summary_stats(self):
        """Generate summary statistics"""
        vulnerabilities_list = list(self.vulnerabilities)
        
        summary = {
            'total': len(vulnerabilities_list),
            'critical': len([v for v in vulnerabilities_list if v.severity == 'CRITICAL']),
            'high': len([v for v in vulnerabilities_list if v.severity == 'HIGH']),
            'medium': len([v for v in vulnerabilities_list if v.severity == 'MEDIUM']),
            'low': len([v for v in vulnerabilities_list if v.severity == 'LOW']),
            'by_type': {}
        }
        
        # Count by vulnerability type
        for vuln in vulnerabilities_list:
            vuln_type = vuln.vulnerability_type
            if vuln_type not in summary['by_type']:
                summary['by_type'][vuln_type] = 0
            summary['by_type'][vuln_type] += 1
        
        return summary
    
    def _generate_html_vulnerability_table(self, include_details=True):
        """Generate HTML table of vulnerabilities"""
        if not list(self.vulnerabilities):
            return "<p>No vulnerabilities found.</p>"
        
        table_html = """
        <table class="vulnerability-table">
            <thead>
                <tr>
                    <th>ID</th>
                    <th>Type</th>
                    <th>Severity</th>
                    <th>URL</th>
                    <th>Description</th>
                    {}
                </tr>
            </thead>
            <tbody>
        """.format('<th>Payload</th><th>Technical Details</th>' if include_details else '')
        
        for vuln in self.vulnerabilities:
            severity_class = vuln.severity.lower()
            
            row_html = f"""
                <tr class="severity-{severity_class}">
                    <td>{vuln.id}</td>
                    <td>{vuln.vulnerability_type}</td>
                    <td><span class="severity-badge {severity_class}">{vuln.severity}</span></td>
                    <td><a href="{vuln.url}" target="_blank">{vuln.url[:50]}...</a></td>
                    <td>{vuln.description}</td>
            """
            
            if include_details:
                row_html += f"""
                    <td><code>{vuln.payload or 'N/A'}</code></td>
                    <td>{vuln.technical_details or 'N/A'}</td>
                """
            
            row_html += "</tr>"
            table_html += row_html
        
        table_html += "</tbody></table>"
        
        return table_html
    
    def _get_html_template(self):
        """Get HTML report template"""
        return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>WebVuln Scanner Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 20px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .header {{ text-align: center; border-bottom: 2px solid #333; padding-bottom: 20px; margin-bottom: 30px; }}
        .summary {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 30px; }}
        .summary-card {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 8px; text-align: center; }}
        .summary-card h3 {{ margin: 0; font-size: 2em; }}
        .summary-card p {{ margin: 5px 0 0 0; }}
        .vulnerability-table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
        .vulnerability-table th, .vulnerability-table td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
        .vulnerability-table th {{ background-color: #f2f2f2; font-weight: bold; }}
        .severity-critical {{ background-color: #ffebee; }}
        .severity-high {{ background-color: #fff3e0; }}
        .severity-medium {{ background-color: #fff8e1; }}
        .severity-low {{ background-color: #f3e5f5; }}
        .severity-badge {{ padding: 4px 8px; border-radius: 4px; color: white; font-size: 0.8em; }}
        .severity-badge.critical {{ background-color: #d32f2f; }}
        .severity-badge.high {{ background-color: #f57c00; }}
        .severity-badge.medium {{ background-color: #fbc02d; color: #333; }}
        .severity-badge.low {{ background-color: #7b1fa2; }}
        .info-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 30px; }}
        .info-card {{ background: #f9f9f9; padding: 15px; border-radius: 8px; }}
        code {{ background: #f4f4f4; padding: 2px 4px; border-radius: 3px; font-family: monospace; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>WebVuln Scanner Report</h1>
            <h2>Security Assessment Report</h2>
        </div>
        
        <div class="info-grid">
            <div class="info-card">
                <h3>Scan Information</h3>
                <p><strong>Scan ID:</strong> {scan_id}</p>
                <p><strong>Target URL:</strong> {target_url}</p>
                <p><strong>Scan Type:</strong> {scan_type}</p>
                <p><strong>Started:</strong> {scan_date}</p>
                <p><strong>Completed:</strong> {completion_date}</p>
            </div>
            <div class="info-card">
                <h3>Risk Assessment</h3>
                <p>This report contains the results of an automated vulnerability assessment. Please review all findings and implement appropriate security measures.</p>
            </div>
        </div>
        
        <div class="summary">
            <div class="summary-card">
                <h3>{total_vulns}</h3>
                <p>Total Vulnerabilities</p>
            </div>
            <div class="summary-card" style="background: linear-gradient(135deg, #d32f2f 0%, #f57c00 100%);">
                <h3>{critical_count}</h3>
                <p>Critical</p>
            </div>
            <div class="summary-card" style="background: linear-gradient(135deg, #f57c00 0%, #fbc02d 100%);">
                <h3>{high_count}</h3>
                <p>High</p>
            </div>
            <div class="summary-card" style="background: linear-gradient(135deg, #fbc02d 0%, #388e3c 100%);">
                <h3>{medium_count}</h3>
                <p>Medium</p>
            </div>
            <div class="summary-card" style="background: linear-gradient(135deg, #388e3c 0%, #1976d2 100%);">
                <h3>{low_count}</h3>
                <p>Low</p>
            </div>
        </div>
        
        <h2>Vulnerability Details</h2>
        {vulnerability_table}
        
        <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #ddd; text-align: center; color: #666;">
            <p>Generated by WebVuln Scanner on {completion_date}</p>
        </div>
    </div>
</body>
</html>
        """