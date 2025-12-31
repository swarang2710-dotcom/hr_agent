"""
Resume Processor Service

Handles PDF and DOCX parsing with OCR fallback for text extraction failures.
Extracts structured information from resumes.
"""
import re
import io
import base64
from typing import Optional, Tuple
from pathlib import Path

from app.recruitment.schemas import (
    ExtractedResume,
    ContactDetails,
    Education,
    WorkExperience,
    Certification,
    Skill,
    SkillCategory,
)
from app.utils.logging_config import get_resume_logger

logger = get_resume_logger()


class ResumeProcessor:
    """
    Service for processing resumes in PDF and DOCX formats.
    Extracts structured candidate information with OCR fallback.
    """
    
    def __init__(self):
        self._ocr_available = self._check_ocr_availability()
        logger.info(f"ResumeProcessor initialized. OCR available: {self._ocr_available}")
    
    def _check_ocr_availability(self) -> bool:
        """Check if OCR dependencies are available."""
        try:
            import pytesseract
            from PIL import Image
            return True
        except ImportError:
            logger.warning("OCR dependencies not installed. OCR fallback disabled.")
            return False
    
    def process_resume(
        self, 
        file_content: bytes, 
        file_name: str
    ) -> ExtractedResume:
        """
        Process a resume file and extract structured information.
        
        Args:
            file_content: Raw file bytes
            file_name: Original file name with extension
            
        Returns:
            ExtractedResume with structured data
        """
        logger.info(f"Processing resume: {file_name}")
        
        file_ext = Path(file_name).suffix.lower()
        
        # Extract raw text based on file type
        if file_ext == ".pdf":
            raw_text, confidence = self._extract_from_pdf(file_content)
        elif file_ext in [".docx", ".doc"]:
            raw_text, confidence = self._extract_from_docx(file_content)
        else:
            raise ValueError(f"Unsupported file format: {file_ext}")
        
        if not raw_text or len(raw_text.strip()) < 50:
            logger.warning("Text extraction failed or insufficient. Attempting OCR...")
            if self._ocr_available and file_ext == ".pdf":
                raw_text, confidence = self._extract_with_ocr(file_content)
            else:
                confidence = 0.3
        
        # Parse structured information
        extracted = self._parse_resume_text(raw_text, confidence)
        logger.info(f"Resume processed successfully. Confidence: {confidence:.2f}")
        
        return extracted
    
    def process_base64(self, base64_content: str, file_name: str) -> ExtractedResume:
        """
        Process a base64 encoded resume file.
        
        Args:
            base64_content: Base64 encoded file content
            file_name: Original file name
            
        Returns:
            ExtractedResume with structured data
        """
        file_content = base64.b64decode(base64_content)
        return self.process_resume(file_content, file_name)
    
    def _extract_from_pdf(self, content: bytes) -> Tuple[str, float]:
        """Extract text from PDF using PyMuPDF (fitz)."""
        try:
            import fitz  # PyMuPDF
            
            doc = fitz.open(stream=content, filetype="pdf")
            text_parts = []
            
            for page in doc:
                text_parts.append(page.get_text())
            
            doc.close()
            text = "\n".join(text_parts)
            
            # Confidence based on text quality
            confidence = 1.0 if len(text) > 200 else 0.7
            return text, confidence
            
        except Exception as e:
            logger.error(f"PDF extraction failed: {e}")
            return "", 0.0
    
    def _extract_from_docx(self, content: bytes) -> Tuple[str, float]:
        """Extract text from DOCX using python-docx."""
        try:
            from docx import Document
            
            doc = Document(io.BytesIO(content))
            text_parts = []
            
            for para in doc.paragraphs:
                text_parts.append(para.text)
            
            # Also extract from tables
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text_parts.append(cell.text)
            
            text = "\n".join(text_parts)
            confidence = 1.0 if len(text) > 200 else 0.7
            return text, confidence
            
        except Exception as e:
            logger.error(f"DOCX extraction failed: {e}")
            return "", 0.0
    
    def _extract_with_ocr(self, content: bytes) -> Tuple[str, float]:
        """Extract text using OCR (fallback for scanned PDFs)."""
        try:
            import pytesseract
            from PIL import Image
            import fitz
            
            doc = fitz.open(stream=content, filetype="pdf")
            text_parts = []
            
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x zoom for better OCR
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                text_parts.append(pytesseract.image_to_string(img))
            
            doc.close()
            text = "\n".join(text_parts)
            
            # OCR typically has lower confidence
            confidence = 0.8 if len(text) > 200 else 0.5
            return text, confidence
            
        except Exception as e:
            logger.error(f"OCR extraction failed: {e}")
            return "", 0.0
    
    def _parse_resume_text(self, text: str, confidence: float) -> ExtractedResume:
        """Parse raw text into structured resume data."""
        
        # Extract candidate name (usually first line or after "Name:")
        name = self._extract_name(text)
        
        # Extract contact details
        contact = self._extract_contact(text)
        
        # Extract summary/objective
        summary = self._extract_summary(text)
        
        # Extract education
        education = self._extract_education(text)
        
        # Extract work experience
        experience = self._extract_work_experience(text)
        
        # Extract skills (basic extraction, full processing by SkillExtractor)
        skills = self._extract_raw_skills(text)
        
        # Extract certifications
        certifications = self._extract_certifications(text)
        
        # Calculate total experience
        total_exp = self._calculate_total_experience(experience)
        
        return ExtractedResume(
            candidate_name=name,
            contact=contact,
            summary=summary,
            education=education,
            work_experience=experience,
            skills=skills,
            certifications=certifications,
            total_experience_years=total_exp,
            raw_text=text,
            extraction_confidence=confidence
        )
    
    def _extract_name(self, text: str) -> str:
        """Extract candidate name from resume text."""
        lines = text.strip().split('\n')
        
        # Try pattern matching for "Name:" format
        for line in lines[:10]:
            name_match = re.search(r'(?:name\s*[:\-]?\s*)([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)', 
                                   line, re.IGNORECASE)
            if name_match:
                return name_match.group(1).strip()
        
        # First non-empty line that looks like a name
        for line in lines[:5]:
            line = line.strip()
            if line and len(line) < 50:
                # Check if it looks like a name (2-4 capitalized words)
                words = line.split()
                if 2 <= len(words) <= 4:
                    if all(w[0].isupper() for w in words if w):
                        # Exclude common non-name headers
                        if not any(kw in line.lower() for kw in 
                                   ['resume', 'curriculum', 'vitae', 'cv', 'objective']):
                            return line
        
        return "Unknown Candidate"
    
    def _extract_contact(self, text: str) -> ContactDetails:
        """Extract contact information."""
        # Email pattern
        email_match = re.search(r'[\w.+-]+@[\w-]+\.[\w.-]+', text)
        email = email_match.group(0) if email_match else None
        
        # Phone pattern (various formats)
        phone_patterns = [
            r'\+?1?[-.\s]?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}',
            r'\+?[0-9]{10,12}',
            r'\+?[0-9]{2,3}[-.\s][0-9]{5,10}'
        ]
        phone = None
        for pattern in phone_patterns:
            phone_match = re.search(pattern, text)
            if phone_match:
                phone = phone_match.group(0)
                break
        
        # LinkedIn pattern
        linkedin_match = re.search(r'linkedin\.com/in/[\w-]+', text, re.IGNORECASE)
        linkedin = f"https://{linkedin_match.group(0)}" if linkedin_match else None
        
        # Location - look for city, state patterns
        location_pattern = r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?),?\s*([A-Z]{2})\b'
        location_match = re.search(location_pattern, text)
        location = f"{location_match.group(1)}, {location_match.group(2)}" if location_match else None
        
        return ContactDetails(
            email=email,
            phone=phone,
            linkedin=linkedin,
            location=location
        )
    
    def _extract_summary(self, text: str) -> Optional[str]:
        """Extract professional summary or objective."""
        patterns = [
            r'(?:summary|objective|profile)[:\s]*\n?(.*?)(?=\n\s*\n|education|experience|skills)',
            r'(?:professional summary|career objective)[:\s]*\n?(.*?)(?=\n\s*\n|education|experience)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                summary = match.group(1).strip()
                if len(summary) > 20:
                    return summary[:500]  # Limit length
        
        return None
    
    def _extract_education(self, text: str) -> list[Education]:
        """Extract education entries."""
        education_list = []
        
        # Find education section
        edu_section = re.search(
            r'(?:education|academic|qualification)s?[:\s]*\n(.*?)(?=\n\s*(?:experience|skills|certif|project|work)|$)',
            text, re.IGNORECASE | re.DOTALL
        )
        
        if edu_section:
            edu_text = edu_section.group(1)
            
            # Common degree patterns
            degree_patterns = [
                r"((?:Bachelor'?s?|Master'?s?|Ph\.?D\.?|B\.?S\.?|M\.?S\.?|B\.?A\.?|M\.?A\.?|B\.?Tech|M\.?Tech|MBA)[^,\n]*)",
                r"((?:Bachelor|Master|Doctor)\s+of\s+[A-Za-z\s]+)",
            ]
            
            for pattern in degree_patterns:
                matches = re.findall(pattern, edu_text, re.IGNORECASE)
                for match in matches:
                    # Try to find associated institution
                    lines = edu_text.split('\n')
                    institution = "Unknown University"
                    
                    for i, line in enumerate(lines):
                        if match.lower() in line.lower():
                            # Check surrounding lines for institution
                            for j in range(max(0, i-1), min(len(lines), i+2)):
                                inst_match = re.search(
                                    r'(?:university|college|institute|school)[^,\n]*',
                                    lines[j], re.IGNORECASE
                                )
                                if inst_match:
                                    institution = inst_match.group(0).strip()
                                    break
                    
                    education_list.append(Education(
                        degree=match.strip(),
                        institution=institution
                    ))
        
        return education_list[:5]  # Limit to 5 entries
    
    def _extract_work_experience(self, text: str) -> list[WorkExperience]:
        """Extract work experience entries."""
        experience_list = []
        
        # Find experience section
        exp_section = re.search(
            r'(?:experience|employment|work\s+history)[:\s]*\n(.*?)(?=\n\s*(?:education|skills|certif|project)|$)',
            text, re.IGNORECASE | re.DOTALL
        )
        
        if exp_section:
            exp_text = exp_section.group(1)
            
            # Look for job title patterns
            # Pattern: Job Title at/- Company or Company | Job Title
            job_patterns = [
                r'([A-Z][A-Za-z\s]+(?:Engineer|Developer|Manager|Analyst|Designer|Lead|Director|Specialist|Consultant))\s*(?:at|[-–]|,)\s*([A-Za-z0-9\s&.,]+)',
                r'([A-Za-z0-9\s&.,]+)\s*(?:\||[-–])\s*([A-Z][A-Za-z\s]+(?:Engineer|Developer|Manager|Analyst|Designer|Lead|Director|Specialist|Consultant))',
            ]
            
            lines = exp_text.split('\n')
            for line in lines:
                for pattern in job_patterns:
                    match = re.search(pattern, line)
                    if match:
                        title = match.group(1).strip()
                        company = match.group(2).strip()
                        
                        # Check if we already have this entry
                        exists = any(
                            e.job_title.lower() == title.lower() and 
                            e.company.lower() == company.lower() 
                            for e in experience_list
                        )
                        
                        if not exists and len(title) < 100 and len(company) < 100:
                            experience_list.append(WorkExperience(
                                job_title=title,
                                company=company
                            ))
                        break
        
        return experience_list[:10]  # Limit to 10 entries
    
    def _extract_raw_skills(self, text: str) -> list[Skill]:
        """Extract raw skills for further processing by SkillExtractor."""
        skills = []
        
        # Find skills section
        skills_section = re.search(
            r'(?:skills|technical\s+skills|competencies|technologies)[:\s]*\n?(.*?)(?=\n\s*(?:experience|education|certif|project)|$)',
            text, re.IGNORECASE | re.DOTALL
        )
        
        if skills_section:
            skills_text = skills_section.group(1)
            
            # Split by common delimiters
            skill_items = re.split(r'[,;•|·\n]', skills_text)
            
            for item in skill_items:
                item = item.strip()
                # Clean up and validate
                if item and 2 < len(item) < 50:
                    # Remove common prefixes
                    item = re.sub(r'^[-•·]\s*', '', item)
                    if item and not item.lower().startswith(('and', 'or', 'the')):
                        skills.append(Skill(
                            name=item,
                            normalized_name=item.lower().strip(),
                            category=SkillCategory.TECHNICAL  # Default, will be re-categorized
                        ))
        
        return skills[:50]  # Limit to 50 skills
    
    def _extract_certifications(self, text: str) -> list[Certification]:
        """Extract certifications."""
        certifications = []
        
        # Find certifications section
        cert_section = re.search(
            r'(?:certification|certificate|credential)s?[:\s]*\n?(.*?)(?=\n\s*(?:experience|education|skills|project)|$)',
            text, re.IGNORECASE | re.DOTALL
        )
        
        if cert_section:
            cert_text = cert_section.group(1)
            lines = cert_text.split('\n')
            
            for line in lines:
                line = line.strip()
                if line and len(line) > 5 and len(line) < 150:
                    # Clean up
                    line = re.sub(r'^[-•·]\s*', '', line)
                    if line:
                        certifications.append(Certification(name=line))
        
        # Also look for common cert patterns anywhere in text
        common_certs = [
            r'(AWS\s+(?:Certified\s+)?[\w\s]+)',
            r'(Azure\s+(?:Certified\s+)?[\w\s]+)',
            r'(Google\s+Cloud\s+(?:Certified\s+)?[\w\s]+)',
            r'(PMP|SCRUM\s+Master|CSM|CISSP|CISA)',
            r'(Certified\s+[\w\s]+)',
        ]
        
        for pattern in common_certs:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if not any(c.name.lower() == match.lower() for c in certifications):
                    certifications.append(Certification(name=match.strip()))
        
        return certifications[:10]  # Limit to 10 certs
    
    def _calculate_total_experience(self, experiences: list[WorkExperience]) -> Optional[float]:
        """Calculate total years of experience from work history."""
        # This is a simplified calculation
        # In production, parse dates more accurately
        return float(len(experiences)) if experiences else None


# Singleton instance
_processor_instance = None


def get_resume_processor() -> ResumeProcessor:
    """Get singleton ResumeProcessor instance."""
    global _processor_instance
    if _processor_instance is None:
        _processor_instance = ResumeProcessor()
    return _processor_instance
