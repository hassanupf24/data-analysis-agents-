"""
Claim Classifier Module

Deterministically classifies analytical claims into types based on
linguistic patterns and structure. No ML models - uses rule-based
pattern matching for reproducibility.
"""

import re
from typing import List, Tuple, Optional
from insight_validation_agent.schemas import ClaimType, ClaimInput


# Pattern definitions for claim type detection
# Each pattern is a tuple of (regex_pattern, claim_type, confidence_weight)
CLAIM_PATTERNS: List[Tuple[str, ClaimType, float]] = [
    # Causal patterns (strongest indicators)
    (r'\b(caused?|causes?|because|due to|led to|leads? to|resulted? in|results? in)\b', 
     ClaimType.CAUSAL, 1.0),
    (r'\b(effect of|impact of|influenced? by|driven by|attributed? to)\b', 
     ClaimType.CAUSAL, 0.9),
    (r'\b(increases?|decreases?|reduces?|improves?|worsens?).+\b(by|when|if)\b', 
     ClaimType.CAUSAL, 0.7),
    
    # Predictive patterns (NOTE: 'should' is in prescriptive, not predictive)
    (r'\b(will|would|expect(s|ed)?|predict(s|ed)?|forecast(s|ed)?|project(s|ed)?)\b', 
     ClaimType.PREDICTIVE, 0.9),
    (r'\b(future|upcoming|next|anticipated?|likely to)\b', 
     ClaimType.PREDICTIVE, 0.7),
    
    # Prescriptive patterns
    (r'\b(should|must|need to|recommend(s)?|suggest(s)?|advise(s)?|require(s)?)\b', 
     ClaimType.PRESCRIPTIVE, 0.8),
    (r'\b(best practice|optimal|better to|preferable)\b', 
     ClaimType.PRESCRIPTIVE, 0.7),
    
    # Comparative patterns
    (r'\b(more than|less than|greater than|fewer than|higher than|lower than)\b', 
     ClaimType.COMPARATIVE, 0.9),
    (r'\b(compared to|relative to|versus|vs\.?|against)\b', 
     ClaimType.COMPARATIVE, 0.9),
    (r'\b(difference|different|differ(s)?|gap|disparity|outperform(s)?)\b', 
     ClaimType.COMPARATIVE, 0.7),
    (r'\b(increased?|decreased?|grew|declined?|rose|fell|doubled|tripled)\b', 
     ClaimType.COMPARATIVE, 0.6),
    
    # Correlational patterns
    (r'\b(correlat(es?|ed|ion)|associat(es?|ed|ion)|relationship|related to)\b', 
     ClaimType.CORRELATIONAL, 1.0),
    (r'\b(linked to|connected to|varies? with|co-occur(s)?)\b', 
     ClaimType.CORRELATIONAL, 0.8),
    (r'\b(tend(s)? to|often|usually|typically).+\b(when|where|if)\b', 
     ClaimType.CORRELATIONAL, 0.5),
    
    # Descriptive patterns (weakest - fallback)
    (r'\b(is|are|was|were|has|have|shows?|indicates?|reveals?)\b', 
     ClaimType.DESCRIPTIVE, 0.3),
    (r'\b(average|mean|median|total|count|percentage|proportion)\b', 
     ClaimType.DESCRIPTIVE, 0.5),
    (r'\b(most|majority|minority|few|many|some|all|none)\b', 
     ClaimType.DESCRIPTIVE, 0.4),
]

# Words that upgrade correlation to potential causation claim
CAUSAL_UPGRADE_WORDS = {
    'lead', 'leads', 'causes', 'cause', 'results', 'result', 'drives', 'drive', 'triggers', 'trigger',
    'produces', 'produce', 'creates', 'create', 'generates', 'generate', 'induces', 'induce', 'provokes', 'provoke',
    'because', 'therefore', 'thus', 'hence', 'consequently', 'due'
}

# Words that suggest overstatement
OVERSTATEMENT_WORDS = {
    'always', 'never', 'all', 'none', 'every', 'completely',
    'absolutely', 'definitely', 'certainly', 'undoubtedly',
    'proves', 'proven', 'conclusively', 'unquestionably'
}

# Hedging words that may soften claims
HEDGING_WORDS = {
    'may', 'might', 'could', 'possibly', 'potentially',
    'suggests', 'appears', 'seems', 'likely', 'probably',
    'approximately', 'roughly', 'about', 'around'
}


class ClaimClassifier:
    """
    Rule-based claim classifier for analytical statements.
    
    Uses deterministic pattern matching to classify claims into types:
    - DESCRIPTIVE: Describes what is in the data
    - COMPARATIVE: Compares groups or time periods
    - CORRELATIONAL: Suggests association between variables
    - CAUSAL: Implies cause-effect relationship
    - PREDICTIVE: Makes predictions about future/unseen
    - PRESCRIPTIVE: Recommends actions based on data
    """
    
    def __init__(self):
        """Initialize the classifier with compiled patterns."""
        self.patterns = [
            (re.compile(pattern, re.IGNORECASE), claim_type, weight)
            for pattern, claim_type, weight in CLAIM_PATTERNS
        ]
    
    def classify(self, claim: ClaimInput) -> Tuple[ClaimType, float]:
        """
        Classify a claim into a type.
        
        Args:
            claim: The claim to classify
            
        Returns:
            Tuple of (ClaimType, confidence_score)
        """
        # If claim type is already specified, use it
        if claim.claim_type is not None:
            return claim.claim_type, 1.0
        
        # Extract claim text
        text = claim.claim_text
        
        # Calculate scores for each claim type
        type_scores = {ct: 0.0 for ct in ClaimType}
        
        for pattern, claim_type, weight in self.patterns:
            matches = pattern.findall(text)
            if matches:
                # Add weight for each match, with diminishing returns
                match_score = weight * (1 + 0.2 * min(len(matches) - 1, 3))
                type_scores[claim_type] += match_score
        
        # Find the type with highest score
        best_type = max(type_scores, key=type_scores.get)
        best_score = type_scores[best_type]
        
        # Default to descriptive if no strong patterns found
        if best_score < 0.3:
            return ClaimType.DESCRIPTIVE, 0.3
        
        # Normalize confidence to 0-1 range (cap at 1.0)
        confidence = min(best_score / 2.0, 1.0)
        
        return best_type, confidence
    
    def extract_variables(self, claim: ClaimInput) -> List[str]:
        """
        Extract variable names mentioned in the claim.
        
        Args:
            claim: The claim to extract variables from
            
        Returns:
            List of potential variable names
        """
        # If variables are already specified, use them
        if claim.variables_mentioned:
            return claim.variables_mentioned
        
        text = claim.claim_text
        
        # Look for quoted terms (often variable names)
        quoted = re.findall(r'"([^"]+)"|\'([^\']+)\'', text)
        variables = [q[0] or q[1] for q in quoted]
        
        # Look for capitalized multi-word terms (potential column names)
        capitalized = re.findall(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b', text)
        variables.extend(capitalized)
        
        # Look for underscore_separated terms
        underscored = re.findall(r'\b([a-z]+(?:_[a-z]+)+)\b', text.lower())
        variables.extend(underscored)
        
        return list(set(variables))
    
    def extract_quantifiers(self, claim: ClaimInput) -> List[str]:
        """
        Extract quantitative assertions from the claim.
        
        Args:
            claim: The claim to extract quantifiers from
            
        Returns:
            List of quantitative assertions
        """
        # If quantifiers are already specified, use them
        if claim.quantifiers:
            return claim.quantifiers
        
        text = claim.claim_text
        quantifiers = []
        
        # Percentages (capture number with % sign)
        percentages = re.findall(r'(\d+(?:\.\d+)?%)', text)
        quantifiers.extend(percentages)
        
        # Numerical values with units
        numbers_with_units = re.findall(
            r'\b(\d+(?:,\d{3})*(?:\.\d+)?\s*(?:million|billion|thousand|k|m|b)?)\b',
            text, re.IGNORECASE
        )
        quantifiers.extend(numbers_with_units)
        
        # Relative terms
        relative_patterns = [
            r'\b(doubled|tripled|quadrupled|halved)\b',
            r'\b(\d+x|\d+\.\d+x)\b',
            r'\b(twice|three times|four times)\b',
            r'\b(significant(?:ly)?|substantial(?:ly)?|marginal(?:ly)?)\b',
        ]
        for pattern in relative_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            quantifiers.extend(matches)
        
        return list(set(quantifiers))
    
    def detect_overstatement_risk(self, claim: ClaimInput) -> Tuple[bool, List[str]]:
        """
        Detect if a claim may be overstated.
        
        Args:
            claim: The claim to check
            
        Returns:
            Tuple of (is_at_risk, list_of_overstatement_words_found)
        """
        text = claim.claim_text.lower()
        found_words = []
        
        for word in OVERSTATEMENT_WORDS:
            if re.search(r'\b' + word + r'\b', text):
                found_words.append(word)
        
        return len(found_words) > 0, found_words
    
    def detect_hedging(self, claim: ClaimInput) -> Tuple[bool, List[str]]:
        """
        Detect if a claim contains hedging language.
        
        Args:
            claim: The claim to check
            
        Returns:
            Tuple of (has_hedging, list_of_hedging_words_found)
        """
        text = claim.claim_text.lower()
        found_words = []
        
        for word in HEDGING_WORDS:
            if re.search(r'\b' + word + r'\b', text):
                found_words.append(word)
        
        return len(found_words) > 0, found_words
    
    def check_causation_language(self, claim: ClaimInput) -> bool:
        """
        Check if a claim uses causal language.
        
        Args:
            claim: The claim to check
            
        Returns:
            True if causal language is detected
        """
        text = claim.claim_text.lower()
        
        for word in CAUSAL_UPGRADE_WORDS:
            if re.search(r'\b' + word + r'\b', text):
                return True
        
        return False
