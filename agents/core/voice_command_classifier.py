"""
Voice Command Classifier - Intent & Entity Extraction for Polish Voice Commands

Classifies voice commands into specific intents and extracts relevant entities
for routing to specialized workflows in the ARGUS demo system.
"""

import re
from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage


class CommandIntent(str, Enum):
    """Voice command intent types for demo scenarios"""
    DISPLAY_CARD = "display_card"           # "wyświetl kartę dla projektu X"
    REPORT_DEFECT = "report_defect"         # "mam problem z przypaleniami"
    NEW_PROJECT = "new_project"             # "mam nowy projekt podobny do X"
    COMPARE_PROJECTS = "compare_projects"   # "porównaj projekty X i Y"
    GENERAL = "general"                     # Generic query


@dataclass
class VoiceCommand:
    """Structured voice command with intent and extracted entities"""
    intent: CommandIntent
    entities: Dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.0
    original_text: str = ""

    @property
    def project_name(self) -> Optional[str]:
        """Extract project name from entities"""
        return self.entities.get("project_name")

    @property
    def defect_type(self) -> Optional[str]:
        """Extract defect type from entities"""
        return self.entities.get("defect_type")

    @property
    def similar_projects(self) -> List[str]:
        """Extract list of similar project names"""
        return self.entities.get("similar_projects", [])


class VoiceCommandClassifier:
    """
    Classifies Polish voice commands using pattern matching + LLM reasoning

    Strategy:
    1. Fast regex-based pattern matching for common commands
    2. LLM fallback for complex or ambiguous queries
    3. Entity extraction with named patterns
    """

    # Regex patterns for quick intent detection (lowercase + intent keywords)
    INTENT_DETECTION_PATTERNS = {
        CommandIntent.DISPLAY_CARD: [
            r"wyświetl.*?kart[ęa].*?parametr",
            r"pokaż.*?(?:kart[ęa]|parametr)",
            r"otwórz.*?kart[ęa]",
        ],
        CommandIntent.REPORT_DEFECT: [
            r"mam\s+problem",
            r"(?:występuj[ąe]|pojawia.*?się).*?(?:wad|defekt)",
            r"detal.*?(?:wadliw|problem)",
        ],
        CommandIntent.NEW_PROJECT: [
            r"nowy\s+projekt.*?podobn",
            r"(?:start|rozpoczyn).*?projekt",
        ],
        CommandIntent.COMPARE_PROJECTS: [
            r"porównaj.*?projekt",
        ],
    }

    # Entity extraction patterns (on original text with case)
    ENTITY_PATTERNS = {
        "project_name": [
            r"projektu\s+([A-Z][A-Za-z0-9]+)",  # "projektu GRAFORM"
            r"dla\s+([A-Z][A-Za-z0-9]+)",  # "dla GRAFORM"
            r"karty\s+([A-Z][A-Za-z0-9]+)",  # "karty GRAFORM"
        ],
        "defect_type": [
            r"(przypaleni[ami]?|naciek[ami]?|wgłębieni[ami]?|pęcherz[ami]?|rysk[ami]?|zniekształceni[ami]?|kruch[ości]?)",
        ],
        "similar_projects": [
            r"podobn.*?do\s+([A-Z][A-Za-z0-9]+)",
            r"jak\s+([A-Z][A-Za-z0-9]+)",
        ],
    }

    # Defect type mapping (Polish → canonical)
    DEFECT_TYPES = {
        "przypaleni": "burn_marks",
        "nacieki": "flow_marks",
        "wgłębieni": "sink_marks",
        "pęcherz": "bubbles",
        "rysk": "cracks",
        "zniekształceni": "warpage",
        "kruch": "brittleness",
    }

    def __init__(self, llm: Optional[ChatAnthropic] = None):
        """
        Initialize classifier

        Args:
            llm: Optional LangChain Anthropic LLM for complex classification
        """
        self.llm = llm

    async def classify(
        self,
        transcript: str,
        use_llm: bool = True
    ) -> VoiceCommand:
        """
        Classify voice command and extract entities

        Args:
            transcript: Voice transcript text (Polish)
            use_llm: Whether to use LLM for ambiguous cases

        Returns:
            VoiceCommand with intent, entities, and confidence
        """
        # Step 1: Try fast pattern matching
        command = self._pattern_match(transcript)

        if command.confidence >= 0.8 or not use_llm or not self.llm:
            return command

        # Step 2: LLM-based classification for complex queries
        return await self._llm_classify(transcript)

    def _pattern_match(self, text: str) -> VoiceCommand:
        """
        Fast regex-based pattern matching

        Two-step approach:
        1. Detect intent using lowercase patterns
        2. Extract entities using case-sensitive patterns on original text
        """
        text_lower = text.lower()

        # Step 1: Detect intent
        detected_intent = CommandIntent.GENERAL
        confidence = 0.5

        for intent, patterns in self.INTENT_DETECTION_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, text_lower):
                    detected_intent = intent
                    confidence = 0.9
                    break
            if detected_intent != CommandIntent.GENERAL:
                break

        # Step 2: Extract entities based on intent
        entities = self._extract_entities_by_intent(detected_intent, text)

        return VoiceCommand(
            intent=detected_intent,
            entities=entities,
            confidence=confidence,
            original_text=text
        )

    def _extract_entities_by_intent(
        self,
        intent: CommandIntent,
        text: str
    ) -> Dict[str, Any]:
        """Extract entities based on intent type using case-sensitive patterns"""
        entities = {}

        if intent == CommandIntent.DISPLAY_CARD:
            # Extract project name
            for pattern in self.ENTITY_PATTERNS["project_name"]:
                match = re.search(pattern, text)
                if match:
                    entities["project_name"] = match.group(1).upper()
                    break

        elif intent == CommandIntent.REPORT_DEFECT:
            # Extract defect type
            for pattern in self.ENTITY_PATTERNS["defect_type"]:
                match = re.search(pattern, text.lower())
                if match:
                    defect_pl = match.group(1)
                    # Normalize to base form
                    for base, canonical in self.DEFECT_TYPES.items():
                        if defect_pl.startswith(base):
                            entities["defect_type"] = canonical
                            break
                    if "defect_type" not in entities:
                        entities["defect_type"] = defect_pl
                    break

        elif intent == CommandIntent.NEW_PROJECT:
            # Extract similar project names
            projects = []
            for pattern in self.ENTITY_PATTERNS["similar_projects"]:
                for match in re.finditer(pattern, text):
                    projects.append(match.group(1).upper())

            # Also find projects after "i", "oraz"
            additional = re.findall(r"(?:i|oraz)\s+([A-Z][A-Za-z0-9]+)", text)
            projects.extend([p.upper() for p in additional])

            if projects:
                entities["similar_projects"] = list(set(projects))  # Remove duplicates

        elif intent == CommandIntent.COMPARE_PROJECTS:
            # Extract two project names
            projects = re.findall(r"projekt[ów]?\s+([A-Z][A-Za-z0-9]+)", text)
            if len(projects) >= 2:
                entities["project_names"] = [p.upper() for p in projects[:2]]

        return entities

    async def _llm_classify(self, text: str) -> VoiceCommand:
        """LLM-based classification for complex queries"""
        if not self.llm:
            return VoiceCommand(
                intent=CommandIntent.GENERAL,
                original_text=text,
                confidence=0.3
            )

        system_prompt = """Jesteś asystentem AI klasyfikującym komendy głosowe dla systemu ARGUS (wtryskiwanie tworzyw sztucznych).

Dostępne intencje:
- DISPLAY_CARD: wyświetlanie karty procesu dla projektu
- REPORT_DEFECT: zgłoszenie problemu/wady na detalu
- NEW_PROJECT: uruchomienie nowego projektu podobnego do istniejących
- COMPARE_PROJECTS: porównanie dwóch projektów
- GENERAL: ogólne pytanie

Zwróć odpowiedź w formacie JSON:
{
  "intent": "DISPLAY_CARD" | "REPORT_DEFECT" | "NEW_PROJECT" | "COMPARE_PROJECTS" | "GENERAL",
  "entities": {
    "project_name": "nazwa_projektu",
    "defect_type": "typ_wady",
    "similar_projects": ["projekt1", "projekt2"]
  },
  "confidence": 0.0-1.0
}"""

        user_prompt = f"Klasyfikuj komendę: \"{text}\""

        try:
            response = await self.llm.ainvoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt)
            ])

            # Parse LLM response (simplified - should use structured output)
            import json
            result = json.loads(response.content)

            return VoiceCommand(
                intent=CommandIntent(result["intent"].lower()),
                entities=result.get("entities", {}),
                confidence=result.get("confidence", 0.7),
                original_text=text
            )

        except Exception as e:
            # Fallback to GENERAL on error
            return VoiceCommand(
                intent=CommandIntent.GENERAL,
                original_text=text,
                confidence=0.3
            )


# Quick test examples
if __name__ == "__main__":
    classifier = VoiceCommandClassifier()

    test_commands = [
        "wyświetl mi kartę parametrów dla projektu GRAFORM",
        "mam problem z przypaleniami na tym detalu",
        "nowy projekt podobny do GRAFORM i 2424",
        "porównaj projekt X i Y",
    ]

    import asyncio

    async def test():
        for cmd in test_commands:
            result = await classifier.classify(cmd, use_llm=False)
            print(f"\n{cmd}")
            print(f"  → Intent: {result.intent}")
            print(f"  → Entities: {result.entities}")
            print(f"  → Confidence: {result.confidence}")

    asyncio.run(test())
