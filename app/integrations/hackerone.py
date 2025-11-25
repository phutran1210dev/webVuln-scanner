import requests
import json
from config import Config
import logging

logger = logging.getLogger(__name__)

class HackerOneIntegration:
    """Integration with HackerOne bug bounty platform"""
    
    def __init__(self, api_key=None):
        self.api_key = api_key or Config.HACKERONE_API_KEY
        self.base_url = 'https://api.hackerone.com/v1'
        self.session = requests.Session()
        
        if self.api_key:
            # HackerOne uses API key authentication
            self.session.headers.update({
                'Authorization': f'Bearer {self.api_key}',
                'Content-Type': 'application/json'
            })
    
    def submit_report(self, program_handle, title, description, vulnerability_data, severity='medium'):
        """Submit a vulnerability report to HackerOne"""
        try:
            if not self.api_key:
                return {'success': False, 'error': 'HackerOne API key not configured'}
            
            # Prepare report data
            report_data = {
                'data': {
                    'type': 'report',
                    'attributes': {
                        'team_handle': program_handle,
                        'title': title,
                        'vulnerability_information': self._format_description(description, vulnerability_data),
                        'severity_rating': severity,
                        'impact': self._generate_impact_statement(vulnerability_data)
                    }
                }
            }
            
            response = self.session.post(
                f"{self.base_url}/reports",
                data=json.dumps(report_data)
            )
            
            if response.status_code == 201:
                report_info = response.json()
                return {
                    'success': True,
                    'report_id': report_info['data']['id']
                }
            else:
                logger.error(f"HackerOne submission failed: {response.status_code} - {response.text}")
                return {
                    'success': False,
                    'error': f"Submission failed with status {response.status_code}"
                }
                
        except Exception as e:
            logger.error(f"HackerOne submission error: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def list_programs(self):
        """List available HackerOne programs"""
        try:
            if not self.api_key:
                return {'success': False, 'error': 'HackerOne API key not configured'}
            
            response = self.session.get(f"{self.base_url}/hackers/programs")
            
            if response.status_code == 200:
                programs_data = response.json()
                programs = []
                
                for program in programs_data.get('data', []):
                    programs.append({
                        'handle': program['attributes']['handle'],
                        'name': program['attributes']['name'],
                        'accepts_reports': program['attributes']['submission_state'] == 'open'
                    })
                
                return {'success': True, 'programs': programs}
            else:
                return {
                    'success': False,
                    'error': f"Failed to fetch programs: {response.status_code}"
                }
                
        except Exception as e:
            logger.error(f"HackerOne programs fetch error: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def get_report_status(self, report_id):
        """Get status of a submitted report"""
        try:
            if not self.api_key:
                return {'success': False, 'error': 'HackerOne API key not configured'}
            
            response = self.session.get(f"{self.base_url}/reports/{report_id}")
            
            if response.status_code == 200:
                report_data = response.json()
                report = report_data['data']
                
                return {
                    'success': True,
                    'status': report['attributes']['state'],
                    'details': {
                        'title': report['attributes']['title'],
                        'triaged_at': report['attributes']['triaged_at'],
                        'closed_at': report['attributes']['closed_at'],
                        'bounty_awarded_at': report['attributes']['bounty_awarded_at']
                    }
                }
            else:
                return {
                    'success': False,
                    'error': f"Failed to fetch report status: {response.status_code}"
                }
                
        except Exception as e:
            logger.error(f"HackerOne status check error: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def _format_description(self, description, vulnerability_data):
        """Format vulnerability description for HackerOne"""
        formatted = f"{description}\n\n"
        formatted += f"**Vulnerability Type:** {vulnerability_data.vulnerability_type}\n"
        formatted += f"**Severity:** {vulnerability_data.severity}\n"
        formatted += f"**URL:** {vulnerability_data.url}\n"
        
        if vulnerability_data.payload:
            formatted += f"**Payload:** `{vulnerability_data.payload}`\n"
        
        formatted += f"\n**Technical Details:**\n{vulnerability_data.technical_details or 'See description above'}\n"
        
        return formatted
    
    def _generate_impact_statement(self, vulnerability_data):
        """Generate impact statement based on vulnerability type"""
        impact_templates = {
            'SQL Injection': 'This vulnerability could allow an attacker to access, modify, or delete sensitive data from the database.',
            'Cross-Site Scripting (XSS)': 'This vulnerability could allow an attacker to execute malicious scripts in user browsers, potentially stealing credentials or performing unauthorized actions.',
            'Command Injection': 'This vulnerability could allow an attacker to execute arbitrary commands on the server, potentially leading to complete system compromise.',
            'Local File Inclusion': 'This vulnerability could allow an attacker to read sensitive files from the server, potentially exposing configuration files or source code.',
        }
        
        return impact_templates.get(
            vulnerability_data.vulnerability_type,
            'This vulnerability could potentially compromise the security of the application and user data.'
        )