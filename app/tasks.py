from celery_app import celery
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@celery.task(bind=True)
def start_scan_task(self, scan_id, target_url, scan_type):
    """Background task to perform vulnerability scanning"""
    try:
        from app import create_app, db
        from app.models.scan import Scan, Vulnerability
        from app.scanner import WebVulnScanner
        
        # Create Flask app context
        app = create_app()
        
        with app.app_context():
            logger.info(f"Starting scan task for {target_url} (ID: {scan_id})")
            
            # Update scan status to running
            scan = Scan.query.get(scan_id)
            if not scan:
                raise Exception(f"Scan {scan_id} not found")
            
            scan.status = 'running'
            scan.started_at = datetime.utcnow()
            db.session.commit()
            
            # Initialize scanner
            scanner = WebVulnScanner(target_url)
            
            # Run appropriate scan type
            vulnerabilities = []
            if scan_type == 'owasp':
                vulnerabilities = scanner.run_owasp_scan()
            elif scan_type == 'custom':
                vulnerabilities = scanner.run_custom_scan()
            elif scan_type == 'comprehensive':
                vulnerabilities = scanner.run_comprehensive_scan()
            else:
                raise Exception(f"Unknown scan type: {scan_type}")
            
            # Save vulnerabilities to database
            for vuln_data in vulnerabilities:
                vulnerability = Vulnerability(
                    scan_id=scan_id,
                    vulnerability_type=vuln_data['type'],
                    severity=vuln_data['severity'],
                    url=vuln_data['url'],
                    payload=vuln_data.get('payload', ''),
                    description=vuln_data['description'],
                    technical_details=vuln_data.get('technical_details', ''),
                    remediation=vuln_data.get('remediation', '')
                )
                db.session.add(vulnerability)
            
            # Update scan status to completed
            scan.status = 'completed'
            scan.completed_at = datetime.utcnow()
            db.session.commit()
            
            logger.info(f"Scan completed for {target_url}. Found {len(vulnerabilities)} vulnerabilities")
            
            return {
                'scan_id': scan_id,
                'status': 'completed',
                'vulnerabilities_found': len(vulnerabilities)
            }
        
    except Exception as e:
        logger.error(f"Scan task failed for {target_url}: {str(e)}")
        
        try:
            from app import create_app, db
            from app.models.scan import Scan
            
            app = create_app()
            with app.app_context():
                # Update scan status to failed
                scan = Scan.query.get(scan_id)
                if scan:
                    scan.status = 'failed'
                    scan.error_message = str(e)
                    scan.completed_at = datetime.utcnow()
                    db.session.commit()
        except Exception as db_error:
            logger.error(f"Failed to update scan status: {str(db_error)}")
        
        # Re-raise the exception so Celery marks the task as failed
        raise

@celery.task
def cleanup_old_scans():
    """Periodic task to clean up old scan results"""
    try:
        from datetime import datetime, timedelta
        from app import create_app, db
        from app.models.scan import Scan
        
        app = create_app()
        
        with app.app_context():
            # Delete scans older than 30 days
            cutoff_date = datetime.utcnow() - timedelta(days=30)
            old_scans = Scan.query.filter(Scan.created_at < cutoff_date).all()
            
            for scan in old_scans:
                db.session.delete(scan)
            
            db.session.commit()
            logger.info(f"Cleaned up {len(old_scans)} old scans")
            
            return {'cleaned_scans': len(old_scans)}
        
    except Exception as e:
        logger.error(f"Cleanup task failed: {str(e)}")
        raise

@celery.task
def generate_report_task(scan_id, report_format='html'):
    """Background task to generate reports"""
    try:
        from app import create_app, db
        from app.models.scan import Scan
        from app.reports.generator import ReportGenerator
        
        app = create_app()
        
        with app.app_context():
            scan = Scan.query.get(scan_id)
            if not scan:
                raise Exception(f"Scan {scan_id} not found")
            
            if scan.status != 'completed':
                raise Exception(f"Scan {scan_id} not completed")
            
            report_generator = ReportGenerator(scan)
            
            if report_format == 'html':
                report_content = report_generator.generate_html_report()
            elif report_format == 'pdf':
                report_content = report_generator.generate_pdf_report()
            elif report_format == 'json':
                report_content = report_generator.generate_json_report()
            else:
                raise Exception(f"Unknown report format: {report_format}")
            
            logger.info(f"Report generated for scan {scan_id}")
            return {'scan_id': scan_id, 'format': report_format, 'status': 'completed'}
        
    except Exception as e:
        logger.error(f"Report generation failed for scan {scan_id}: {str(e)}")
        raise