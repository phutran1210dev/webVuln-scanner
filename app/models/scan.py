from app import db
from datetime import datetime
import uuid

class Scan(db.Model):
    __tablename__ = 'scans'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    target_url = db.Column(db.String(2048), nullable=False)
    scan_type = db.Column(db.String(50), nullable=False)  # owasp, custom, comprehensive
    status = db.Column(db.String(50), default='pending')  # pending, running, completed, failed
    task_id = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    error_message = db.Column(db.Text)
    
    # Relationships
    vulnerabilities = db.relationship('Vulnerability', backref='scan', lazy='dynamic', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Scan {self.id}: {self.target_url}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'target_url': self.target_url,
            'scan_type': self.scan_type,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'vulnerabilities_count': self.vulnerabilities.count()
        }

class Vulnerability(db.Model):
    __tablename__ = 'vulnerabilities'
    
    id = db.Column(db.Integer, primary_key=True)
    scan_id = db.Column(db.String(36), db.ForeignKey('scans.id'), nullable=False)
    vulnerability_type = db.Column(db.String(100), nullable=False)
    severity = db.Column(db.String(20), nullable=False)  # CRITICAL, HIGH, MEDIUM, LOW
    url = db.Column(db.String(2048), nullable=False)
    payload = db.Column(db.Text)
    description = db.Column(db.Text)
    technical_details = db.Column(db.Text)
    remediation = db.Column(db.Text)
    found_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Bug bounty submission tracking
    hackerone_report_id = db.Column(db.String(50))
    bugcrowd_submission_id = db.Column(db.String(50))
    submission_status = db.Column(db.String(50))
    
    def __repr__(self):
        return f'<Vulnerability {self.id}: {self.vulnerability_type}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'scan_id': self.scan_id,
            'type': self.vulnerability_type,
            'severity': self.severity,
            'url': self.url,
            'payload': self.payload,
            'description': self.description,
            'technical_details': self.technical_details,
            'remediation': self.remediation,
            'found_at': self.found_at.isoformat() if self.found_at else None,
            'submission_status': self.submission_status
        }