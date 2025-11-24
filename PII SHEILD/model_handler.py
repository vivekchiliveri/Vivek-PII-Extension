"""
PII Shield - Advanced Model Handler v4.3
Complete version with LLM restore functionality
Session-based restoration with persistent storage

v4.3 Changes:
- Added blocklist filter for common label words (Phone, Email, etc.)
- Added UK-specific patterns (postcodes, student refs, phone with spaces)
- Improved word boundary validation to prevent partial matches
- Better entity filtering to reduce false positives
"""

import torch
import re
import json
import uuid
import os
from datetime import datetime
from gliner import GLiNER
from typing import List, Dict, Tuple, Optional
import warnings
from collections import defaultdict

warnings.filterwarnings('ignore')


class AdvancedModelHandler:
    """Advanced PII Detection with Session Management and LLM Restore"""
    
    def __init__(self):
        self.model = None
        self.is_loaded = False
        self.current_model_name = None
        
        # Device selection with Apple Silicon (MPS) support
        if torch.cuda.is_available():
            self.device = "cuda"
        elif torch.backends.mps.is_available():
            self.device = "mps"
            print("[INIT] 🍎 Apple Silicon (MPS) acceleration enabled")
        else:
            self.device = "cpu"
        
        # Session management
        self.sessions_file = 'sessions.json'
        self.sessions = self._load_sessions()
        self.session_history = [
            {
                'session_id': s['session_id'],
                'timestamp': s['timestamp'],
                'text_length': s.get('original_length', 0),
                'pii_count': s.get('entity_count', 0)
            }
            for s in self.sessions.values()
        ]
        
        self.regex_patterns = self._build_patterns()
        self.contextual_keywords = self._build_contextual_keywords()

        # Blocklist: common label words that should NOT be detected as PII
        self.label_blocklist = {
            'phone', 'email', 'address', 'name', 'date', 'dob', 'ssn', 'passport',
            'number', 'id', 'account', 'reference', 'ref', 'mobile', 'cell',
            'contact', 'telephone', 'fax', 'birth', 'birthday', 'full name',
            'first name', 'last name', 'surname', 'given name', 'mail', 'e-mail',
            'zip', 'postal', 'code', 'pin', 'city', 'state', 'country'
        }

        # Minimum length requirements by entity type
        self.min_length_by_type = {
            'person': 3,
            'email': 5,
            'phone': 7,
            'address': 10,
            'ssn': 9,
            'credit card': 13,
            'date': 6,
            'passport': 6,
            'bank account': 5,
        }

    def _load_sessions(self) -> Dict:
        """Load sessions from disk"""
        try:
            if os.path.exists(self.sessions_file):
                with open(self.sessions_file, 'r') as f:
                    print(f"[SESSION] Loading sessions from {self.sessions_file}")
                    return json.load(f)
        except Exception as e:
            print(f"[SESSION] Error loading sessions: {e}")
        return {}

    def _save_sessions(self):
        """Save sessions to disk"""
        try:
            with open(self.sessions_file, 'w') as f:
                json.dump(self.sessions, f, indent=2)
            # print(f"[SESSION] Saved {len(self.sessions)} sessions to disk")
        except Exception as e:
            print(f"[SESSION] Error saving sessions: {e}")
    
    def _build_patterns(self) -> Dict:
        """Build comprehensive regex patterns"""
        return {
            'ssn_exact': {
                'pattern': r'\b(?!000|666|9\d{2})\d{3}-\d{2}-\d{4}\b',
                'priority': 1,
                'confidence': 0.99,
                'label': 'ssn',
            },
            'credit_card_valid': {
                'pattern': r'\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13}|3(?:0[0-5]|[68][0-9])[0-9]{11}|6(?:011|5[0-9]{2})[0-9]{12}|(?:2131|1800|35\d{3})\d{11})\b',
                'priority': 1,
                'confidence': 0.99,
                'label': 'credit card',
            },
            'email_exact': {
                'pattern': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b',
                'priority': 1,
                'confidence': 0.98,
                'label': 'email',
            },
            'passport_format': {
                'pattern': r'\b[A-Z]{1,2}\d{6,9}\b',
                'priority': 1,
                'confidence': 0.96,
                'label': 'passport',
            },
            'ifsc_code': {
                'pattern': r'\b[A-Z]{4}0[A-Z0-9]{6}\b',
                'priority': 1,
                'confidence': 0.97,
                'label': 'ifsc code',
            },
            'pan_format': {
                'pattern': r'\b[A-Z]{5}[0-9]{4}[A-Z]{1}\b',
                'priority': 1,
                'confidence': 0.96,
                'label': 'pan',
            },
            'aadhaar_format': {
                'pattern': r'\b\d{4}\s*\d{4}\s*\d{4}\b',
                'priority': 1,
                'confidence': 0.94,
                'label': 'aadhaar',
            },
            'phone_us': {
                'pattern': r'\b(?:\+?1[-.\s]?)?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})\b',
                'priority': 2,
                'confidence': 0.96,
                'label': 'phone',
            },
            'phone_india': {
                'pattern': r'\b(?:\+?91[-.\s]?)?[6-9]\d{4}[-.\s]?\d{5}\b|\b(?:\+?91[-.\s]?)?[6-9]\d{9}\b',
                'priority': 2,
                'confidence': 0.95,
                'label': 'phone',
            },
            'phone_uk': {
                'pattern': r'\b(?:\+?44[-.\s]?)?(?:7\d{9}|20\d{8})\b',
                'priority': 2,
                'confidence': 0.94,
                'label': 'phone',
            },
            'routing_number': {
                'pattern': r'\b\d{9}\b(?=\s*(?:routing|rtn|aba))',
                'priority': 2,
                'confidence': 0.94,
                'label': 'routing number',
            },
            'iban': {
                'pattern': r'\b[A-Z]{2}\d{2}[A-Z0-9]{1,30}\b',
                'priority': 2,
                'confidence': 0.92,
                'label': 'iban',
            },
            'credit_card_formatted': {
                'pattern': r'\b(?:\d{4}[-\s]?){3}\d{4}\b',
                'priority': 3,
                'confidence': 0.88,
                'label': 'credit card',
            },
            'date_dmy': {
                'pattern': r'\b(0?[1-9]|[12][0-9]|3[01])[-/\.](0?[1-9]|1[0-2])[-/\.](19|20)\d{2}\b',
                'priority': 3,
                'confidence': 0.85,
                'label': 'date',
            },
            'date_ymd': {
                'pattern': r'\b(19|20)\d{2}[-/\.](0?[1-9]|1[0-2])[-/\.](0?[1-9]|[12][0-9]|3[01])\b',
                'priority': 3,
                'confidence': 0.85,
                'label': 'date',
            },
            'ip_address': {
                'pattern': r'\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b',
                'priority': 3,
                'confidence': 0.91,
                'label': 'ip address',
            },
            'mac_address': {
                'pattern': r'\b(?:[0-9A-Fa-f]{2}[:-]){5}(?:[0-9A-Fa-f]{2})\b',
                'priority': 3,
                'confidence': 0.90,
                'label': 'mac address',
            },
            'url': {
                'pattern': r'https?://(?:www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b',
                'priority': 3,
                'confidence': 0.80,
                'label': 'url',
            },
            'invoice_number': {
                'pattern': r'(?:invoice|inv|bill|po)[:\s]+([A-Z0-9\-]{4,20})',
                'priority': 3,
                'confidence': 0.85,
                'label': 'invoice number',
                'flags': re.IGNORECASE
            },
            'bank_account': {
                'pattern': r'(?:account|acc\s*#|account\s*number)[:\s=]*(\d{5,17})',
                'priority': 2,
                'confidence': 0.91,
                'label': 'bank account',
                'flags': re.IGNORECASE
            },
            # UK-specific patterns
            'uk_postcode': {
                'pattern': r'\b[A-Z]{1,2}\d{1,2}[A-Z]?\s*\d[A-Z]{2}\b',
                'priority': 1,
                'confidence': 0.95,
                'label': 'zip code',
            },
            'uk_phone_spaced': {
                'pattern': r'\b(?:\+44\s*)?(?:0?\s*)?7\d{3}\s*\d{3}\s*\d{3}\b',
                'priority': 1,
                'confidence': 0.96,
                'label': 'phone',
            },
            'uk_national_id': {
                'pattern': r'\b\d{4}\s+\d{3}\s+\d{4}\b',
                'priority': 1,
                'confidence': 0.94,
                'label': 'social security',
            },
            # Reference numbers (should NOT be passport)
            'student_ref': {
                'pattern': r'\b[A-Z]{2,4}-\d{6,10}\b',
                'priority': 0,  # High priority to override passport
                'confidence': 0.97,
                'label': 'reference number',
            },
            'exam_id': {
                'pattern': r'\b[A-Z]{3,5}-\d{5,7}\b',
                'priority': 0,
                'confidence': 0.96,
                'label': 'reference number',
            },
        }
    
    def _build_contextual_keywords(self) -> Dict[str, List[str]]:
        """Build contextual keywords"""
        return {
            'ssn': ['ssn', 'social security', 'security number', 'ss#', 'tin'],
            'credit_card': ['credit card', 'card number', 'cc', 'visa', 'mastercard', 'amex'],
            'phone': ['phone', 'mobile', 'cell', 'contact', 'call', 'telephone', 'office'],
            'email': ['email', 'e-mail', 'mail', 'contact', 'approved by'],
            'date': ['date', 'dob', 'birth', 'born', 'effective'],
            'bank_account': ['account', 'account number', 'acct', 'routing'],
        }
    
    def load_model(self, model_name: str = "urchade/gliner_small-v2.1"):
        """Load GLiNER model"""
        try:
            print(f"[MODEL] Loading: {model_name}")
            print(f"[MODEL] Device: {self.device}")
            
            if "small" not in model_name and "tiny" not in model_name:
                model_name = "urchade/gliner_small-v2.1"
                print(f"[MODEL] Using fast model: {model_name}")
            
            self.model = GLiNER.from_pretrained(model_name)
            if self.device == "cuda":
                self.model = self.model.to(self.device)
            elif self.device == "mps":
                self.model = self.model.to(self.device)
            
            self.is_loaded = True
            self.current_model_name = model_name
            print("[MODEL] ✓ Loaded successfully")
            return True
        except Exception as e:
            self.is_loaded = False
            print(f"[MODEL] ✗ Error: {e}")
            raise
    
    def _is_blocklisted(self, entity: Dict) -> bool:
        """Check if entity text is a blocklisted label word"""
        text = entity.get('text', '').lower().strip(':').strip()
        # Check exact match
        if text in self.label_blocklist:
            return True
        # Check if text is just a label word with punctuation
        cleaned = re.sub(r'[^\w\s]', '', text).strip()
        if cleaned in self.label_blocklist:
            return True
        return False

    def _meets_min_length(self, entity: Dict) -> bool:
        """Check if entity meets minimum length for its type"""
        label = entity.get('label', '').lower()
        text = entity.get('text', '')
        min_len = self.min_length_by_type.get(label, 2)
        return len(text) >= min_len

    def _filter_entities(self, entities: List[Dict]) -> List[Dict]:
        """Filter out false positives"""
        filtered = []
        for entity in entities:
            # Skip blocklisted words
            if self._is_blocklisted(entity):
                print(f"[FILTER] Skipping blocklisted: '{entity['text']}'")
                continue

            # Skip entities that don't meet minimum length
            if not self._meets_min_length(entity):
                print(f"[FILTER] Skipping too short: '{entity['text']}' for {entity['label']}")
                continue

            # Skip entities that are just numbers less than 4 digits (likely not PII)
            if entity['text'].isdigit() and len(entity['text']) < 4:
                print(f"[FILTER] Skipping short number: '{entity['text']}'")
                continue

            filtered.append(entity)

        return filtered

    def detect_pii(self, text: str, labels: List[str] = None, threshold: float = 0.15) -> List[Dict]:
        """Multi-layer PII detection with filtering"""
        if not text or not text.strip():
            return []

        try:
            print(f"[DETECT] Processing {len(text)} characters")

            regex_entities = self._detect_with_regex(text)
            print(f"[REGEX] Found {len(regex_entities)} entities")

            context_entities = self._detect_with_context(text)
            print(f"[CONTEXT] Found {len(context_entities)} entities")

            ai_entities = []
            if self.is_loaded:
                ai_entities = self._detect_with_ai(text, labels, threshold)
                print(f"[AI] Found {len(ai_entities)} entities")

            all_entities = self._smart_merge(text, regex_entities, context_entities, ai_entities)

            # Apply filtering to remove false positives
            filtered_entities = self._filter_entities(all_entities)
            print(f"[FILTER] Kept {len(filtered_entities)}/{len(all_entities)} entities after filtering")

            filtered_entities = sorted(filtered_entities, key=lambda x: x['start'])

            print(f"[DETECT] ✓ Total: {len(filtered_entities)} entities")
            return filtered_entities

        except Exception as e:
            print(f"[DETECT] ✗ Error: {e}")
            return []
    
    def _detect_with_regex(self, text: str) -> List[Dict]:
        """Regex detection"""
        entities = []
        sorted_patterns = sorted(self.regex_patterns.items(), key=lambda x: x[1]['priority'])
        
        for pattern_name, pattern_config in sorted_patterns:
            try:
                pattern = pattern_config['pattern']
                flags = pattern_config.get('flags', 0)
                matches = list(re.finditer(pattern, text, flags))
                
                for match in matches:
                    matched_text = match.group(0)
                    if not matched_text or len(matched_text) < 2:
                        continue
                    
                    if self._check_boundaries(text, match.start(), match.end()):
                        continue
                    
                    entities.append({
                        'text': matched_text,
                        'label': pattern_config['label'],
                        'start': match.start(),
                        'end': match.end(),
                        'score': pattern_config['confidence'],
                        'source': 'regex'
                    })
            except Exception as e:
                print(f"[REGEX] Error {pattern_name}: {e}")
                continue
        
        return entities
    
    def _check_boundaries(self, text: str, start: int, end: int) -> bool:
        """Check word boundaries"""
        if start > 0 and text[start - 1].isalnum():
            return True
        if end < len(text) and text[end].isalnum():
            return True
        return False
    
    def _detect_with_context(self, text: str) -> List[Dict]:
        """Context detection"""
        entities = []
        for pii_type, keywords in self.contextual_keywords.items():
            for keyword in keywords:
                pattern = rf'{re.escape(keyword)}[:\s=]*([^\n]{{3,100}})'
                matches = re.finditer(pattern, text, re.IGNORECASE)
                for match in matches:
                    try:
                        value = match.group(1).strip()
                        if len(value) >= 3:
                            entities.append({
                                'text': value,
                                'label': pii_type,
                                'start': match.start(1),
                                'end': match.end(1),
                                'score': 0.82,
                                'source': 'context'
                            })
                    except:
                        continue
        return entities
    
    def _detect_with_ai(self, text: str, labels: List[str] = None, threshold: float = 0.15) -> List[Dict]:
        """AI detection"""
        if not self.is_loaded:
            return []
        
        try:
            if not labels:
                labels = [
                    'person', 'email', 'phone number', 'address', 'social security number',
                    'date of birth', 'credit card', 'bank account', 'ifsc code', 
                    'routing number', 'passport', 'aadhaar', 'pan', 'date', 'zip code'
                ]
            
            entities = self.model.predict_entities(text, labels, threshold=threshold)
            result = []
            for entity in entities:
                result.append({
                    'text': entity['text'],
                    'label': entity['label'].lower().replace(' number', ''),
                    'start': entity['start'],
                    'end': entity['end'],
                    'score': float(entity['score']),
                    'source': 'ai'
                })
            return result
        except Exception as e:
            print(f"[AI] Error: {e}")
            return []
    
    def _smart_merge(self, text: str, regex_entities: List[Dict], 
                     context_entities: List[Dict], ai_entities: List[Dict]) -> List[Dict]:
        """Smart merge entities"""
        all_entities = list(regex_entities)
        
        for ctx_entity in context_entities:
            if not self._has_overlap(ctx_entity, regex_entities):
                all_entities.append(ctx_entity)
        
        for ai_entity in ai_entities:
            if not self._has_overlap(ai_entity, all_entities):
                all_entities.append(ai_entity)
        
        unique = {}
        for entity in all_entities:
            key = (entity['start'], entity['end'], entity['label'])
            if key not in unique or entity['score'] > unique[key]['score']:
                unique[key] = entity
        
        return sorted(unique.values(), key=lambda x: x['start'])
    
    def _has_overlap(self, entity: Dict, entities: List[Dict], threshold: float = 0.5) -> bool:
        """Check overlap"""
        for existing in entities:
            overlap_start = max(entity['start'], existing['start'])
            overlap_end = min(entity['end'], existing['end'])
            
            if overlap_start < overlap_end:
                entity_len = entity['end'] - entity['start']
                if entity_len > 0:
                    overlap_ratio = (overlap_end - overlap_start) / entity_len
                    if overlap_ratio > threshold:
                        return True
        return False
    
    def anonymize_text(self, text: str, entities: List[Dict]) -> Tuple[str, Dict]:
        """Anonymize text with proper position tracking"""
        if not entities:
            return text, {}
        
        try:
            print(f"[ANON] Anonymizing {len(entities)} entities")
            
            non_overlapping = self._remove_overlaps(sorted(entities, key=lambda x: x['start']))
            non_overlapping = sorted(non_overlapping, key=lambda x: x['start'], reverse=True)
            
            result = text
            replacement_map = {}
            entity_counter = {}
            
            for entity in non_overlapping:
                start = entity['start']
                end = entity['end']
                original_text = entity['text']
                label = entity['label']
                
                label_key = label.lower().replace(' ', '_').replace('-', '_')
                
                if label_key not in entity_counter:
                    entity_counter[label_key] = 0
                entity_counter[label_key] += 1
                
                count = entity_counter[label_key]
                placeholder = f"[{label_key.upper()}_{count}]"
                
                result = result[:start] + placeholder + result[end:]
                replacement_map[placeholder] = original_text
            
            print(f"[ANON] ✓ Created {len(replacement_map)} replacements")
            return result, replacement_map
            
        except Exception as e:
            print(f"[ANON] ✗ Error: {e}")
            return text, {}
    
    def _remove_overlaps(self, entities: List[Dict]) -> List[Dict]:
        """Remove overlapping entities"""
        if not entities:
            return []
        
        non_overlapping = [entities[0]]
        
        for entity in entities[1:]:
            has_overlap = False
            
            for i, existing in enumerate(non_overlapping):
                if not (entity['end'] <= existing['start'] or entity['start'] >= existing['end']):
                    has_overlap = True
                    if entity['score'] > existing['score']:
                        non_overlapping[i] = entity
                    break
            
            if not has_overlap:
                non_overlapping.append(entity)
        
        return non_overlapping
    
    # ============================================
    # SESSION MANAGEMENT
    # ============================================
    
    def create_session(self, original_text: str, anonymized_text: str, 
                      replacement_map: Dict, entities: List[Dict]) -> str:
        """Create and store anonymization session"""
        session_id = str(uuid.uuid4())
        
        session = {
            'session_id': session_id,
            'timestamp': datetime.now().isoformat(),
            'original_text': original_text,
            'anonymized_text': anonymized_text,
            'replacement_map': replacement_map,
            'entities': entities,
            'entity_count': len(entities),
            'original_length': len(original_text)
        }
        
        self.sessions[session_id] = session
        self.session_history.append({
            'session_id': session_id,
            'timestamp': session['timestamp'],
            'text_length': len(original_text),
            'pii_count': len(entities)
        })
        
        print(f"[SESSION] ✓ Created: {session_id}")
        self._save_sessions()
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """Get session by ID"""
        session = self.sessions.get(session_id)
        if session:
            print(f"[SESSION] ✓ Retrieved: {session_id}")
        else:
            print(f"[SESSION] ✗ Not found: {session_id}")
        return session
    
    def restore_from_session(self, session_id: str, modified_text: str) -> Tuple[str, Dict]:
        """
        Smart restore from session
        Handles modified/AI-generated text
        """
        session = self.get_session(session_id)
        if not session:
            return modified_text, {}
        
        print(f"[RESTORE] Restoring from session {session_id}")
        replacement_map = session['replacement_map']
        
        return self._smart_restore(modified_text, replacement_map)
    
    def _smart_restore(self, text: str, replacement_map: Dict) -> Tuple[str, Dict]:
        """
        Smart restoration that handles:
        1. Modified placeholders
        2. Reordered content
        3. AI-generated replacements
        """
        result = text
        restoration_stats = {'total': 0, 'restored': 0, 'skipped': 0}
        
        placeholder_pattern = r'\[([A-Z_]+)_(\d+)\]'
        placeholders = re.findall(placeholder_pattern, text)
        
        print(f"[RESTORE] Found {len(placeholders)} placeholders")
        
        sorted_map = sorted(replacement_map.items(), key=lambda x: len(x[0]), reverse=True)
        
        for placeholder, original in sorted_map:
            regex = re.compile(re.escape(placeholder), re.IGNORECASE)
            matches = regex.findall(result)
            
            if matches:
                result = regex.sub(original, result)
                restoration_stats['restored'] += len(matches)
                print(f"[RESTORE] ✓ {placeholder} → {original[:20]}...")
            else:
                restoration_stats['skipped'] += 1
        
        restoration_stats['total'] = len(replacement_map)
        print(f"[RESTORE] Stats: {restoration_stats}")
        
        return result, restoration_stats
    
    # ============================================
    # LLM RESTORE METHODS
    # ============================================
    
    def smart_restore_llm_output(self, llm_output: str, replacement_map: Dict[str, str]) -> Tuple[str, Dict]:
        """
        Smart restoration for LLM-generated content
        Handles:
        - Case variations: [EMAIL_1] vs [email_1]
        - Modified content around placeholders
        - Placeholders in different contexts
        - Multiple occurrences of same placeholder
        
        Args:
            llm_output: Text generated by LLM containing placeholders
            replacement_map: Dict mapping placeholders to original PII
            
        Returns:
            Tuple of (restored_text, statistics)
        """
        
        print(f"[SMART_RESTORE] Processing {len(llm_output)} chars")
        print(f"[SMART_RESTORE] Replacement map: {len(replacement_map)} items")
        
        result = llm_output
        stats = {
            'total_placeholders': len(replacement_map),
            'total': len(replacement_map),
            'restored': 0,
            'not_found': 0,
            'notFound': 0,  # Alternate key name
            'total_replacements': 0,
            'details': []
        }
        
        # Sort by placeholder length (longest first) to avoid partial replacements
        sorted_map = sorted(
            replacement_map.items(), 
            key=lambda x: len(x[0]), 
            reverse=True
        )
        
        for placeholder, original_value in sorted_map:
            # Create case-insensitive regex pattern
            escaped_placeholder = re.escape(placeholder)
            pattern = re.compile(escaped_placeholder, re.IGNORECASE)
            
            # Find all occurrences
            matches = pattern.findall(result)
            occurrence_count = len(matches)
            
            if occurrence_count > 0:
                # Replace all occurrences
                result = pattern.sub(original_value, result)
                stats['restored'] += 1
                stats['total_replacements'] += occurrence_count
                
                stats['details'].append({
                    'placeholder': placeholder,
                    'original': original_value,
                    'found': True,
                    'occurrences': occurrence_count,
                    'status': 'restored'
                })
                
                print(f"[RESTORE] ✓ {placeholder} → {original_value[:20]}... ({occurrence_count}x)")
            else:
                stats['not_found'] += 1
                stats['notFound'] += 1
                stats['details'].append({
                    'placeholder': placeholder,
                    'original': original_value,
                    'found': False,
                    'occurrences': 0,
                    'status': 'not_found'
                })
                
                print(f"[RESTORE] ✗ {placeholder} not found in LLM output")
        
        print(f"[SMART_RESTORE] ✓ Complete: {stats['restored']}/{stats['total_placeholders']} restored")
        print(f"[SMART_RESTORE] Total replacements: {stats['total_replacements']}")
        
        return result, stats
    
    
    def restore_llm_output_from_session(self, session_id: str, llm_output: str) -> Tuple[str, Dict]:
        """
        Restore LLM output using stored session
        
        Args:
            session_id: Session ID from anonymization
            llm_output: Text from LLM containing placeholders
            
        Returns:
            Tuple of (restored_text, statistics)
        """
        session = self.get_session(session_id)
        
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        replacement_map = session.get('replacement_map', {})
        
        if not replacement_map:
            raise ValueError(f"No replacement map in session {session_id}")
        
        return self.smart_restore_llm_output(llm_output, replacement_map)


    def validate_placeholders(self, text: str, replacement_map: Dict[str, str]) -> Dict:
        """
        Validate which placeholders are present in text
        Useful for checking before restoration
        
        Returns:
            Dict with validation results
        """
        validation = {
            'total_expected': len(replacement_map),
            'found': [],
            'missing': [],
            'extra': []
        }
        
        # Check expected placeholders
        for placeholder in replacement_map.keys():
            pattern = re.compile(re.escape(placeholder), re.IGNORECASE)
            if pattern.search(text):
                validation['found'].append(placeholder)
            else:
                validation['missing'].append(placeholder)
        
        # Check for unexpected placeholders in text
        placeholder_pattern = r'\[([A-Z_]+_\d+)\]'
        found_placeholders = set(re.findall(placeholder_pattern, text, re.IGNORECASE))
        expected_placeholders = set(k.strip('[]') for k in replacement_map.keys())
        
        extra = found_placeholders - expected_placeholders
        if extra:
            validation['extra'] = [f'[{p}]' for p in extra]
        
        return validation
    
    # ============================================
    # UTILITY METHODS
    # ============================================
    
    def list_sessions(self) -> List[Dict]:
        """List all sessions"""
        return self.session_history
    
    def delete_session(self, session_id: str) -> bool:
        """Delete session"""
        if session_id in self.sessions:
            del self.sessions[session_id]
            print(f"[SESSION] ✓ Deleted: {session_id}")
            self._save_sessions()
            return True
        return False
    
    def export_session(self, session_id: str) -> Optional[str]:
        """Export session as JSON"""
        session = self.get_session(session_id)
        if session:
            return json.dumps(session, indent=2)
        return None
    
    def get_entity_summary(self, entities: List[Dict]) -> Dict:
        """Get entity summary"""
        summary = defaultdict(int)
        for entity in entities:
            summary[entity['label']] += 1
        return dict(sorted(summary.items(), key=lambda x: x[1], reverse=True))
    
    def process_pii(self, text: str, action: str = 'detect', create_session: bool = True) -> Dict:
        """Complete PII processing with session management"""
        try:
            entities = self.detect_pii(text)
            
            result = {
                'status': 'success',
                'text': text,
                'action': action,
                'entities': entities,
                'entity_count': len(entities),
                'entity_summary': self.get_entity_summary(entities),
                'detected_types': list(set(e['label'] for e in entities))
            }
            
            if action == 'anonymize':
                anonymized_text, replacement_map = self.anonymize_text(text, entities)
                
                result['anonymized_text'] = anonymized_text
                result['replacement_map'] = replacement_map
                
                if create_session:
                    session_id = self.create_session(text, anonymized_text, replacement_map, entities)
                    result['session_id'] = session_id
            
            return result
            
        except Exception as e:
            print(f"[PROCESS] ✗ Error: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }


# ============================================
# TESTING
# ============================================

if __name__ == "__main__":
    print("=" * 70)
    print("PII Shield - Model Handler Test")
    print("=" * 70)
    print("\nThis is a standalone test of model_handler.py")
    print("For the full application, run: python main.py\n")
    
    try:
        print("[TEST] Creating handler...")
        handler = AdvancedModelHandler()
        print("[TEST] ✓ Handler created")
        
        print("\n[TEST] Loading model...")
        handler.load_model()
        
        if handler.is_loaded:
            print("[TEST] ✓ Model loaded successfully")
            
            # Test 1: Basic detection
            test_text = "Contact: john@example.com, Phone: 555-1234"
            print(f"\n[TEST 1] Testing detection: '{test_text}'")
            
            entities = handler.detect_pii(test_text)
            print(f"[TEST 1] ✓ Found {len(entities)} entities")
            
            for entity in entities:
                print(f"  - {entity['label']}: {entity['text']}")
            
            # Test 2: Anonymization
            print(f"\n[TEST 2] Testing anonymization...")
            result = handler.process_pii(test_text, action='anonymize', create_session=True)
            
            if result['status'] == 'success':
                print(f"[TEST 2] ✓ Anonymized: {result['anonymized_text']}")
                print(f"[TEST 2] ✓ Session: {result['session_id']}")
                
                # Test 3: LLM Restore
                llm_output = f"Hello, please contact {result['anonymized_text']}"
                print(f"\n[TEST 3] Testing LLM restore...")
                print(f"[TEST 3] LLM Output: {llm_output}")
                
                restored, stats = handler.smart_restore_llm_output(
                    llm_output,
                    result['replacement_map']
                )
                
                print(f"[TEST 3] ✓ Restored: {restored}")
                print(f"[TEST 3] ✓ Stats: {stats['restored']}/{stats['total']} placeholders")
            else:
                print(f"[TEST 2] ✗ Anonymization failed: {result.get('error')}")
        else:
            print("[TEST] ✗ Model failed to load")
        
        print("\n" + "=" * 70)
        print("✓ Model handler test complete!")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n[TEST] ✗ Error: {e}")
        import traceback
        traceback.print_exc()