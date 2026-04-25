"""
MemoryTwin Persona Engine

Generates personality-driven system prompts for Memory Twins based on profiles and memories.
"""

import logging
from dataclasses import dataclass
from typing import Optional, List, Dict

logger = logging.getLogger(__name__)

# Fallback profiles if config file not available
FALLBACK_PROFILES = {
    "elias-mwangi": {
        "twin_id": "elias-mwangi",
        "display_name": "Elias Mwangi",
        "biography": "A wise elder from Kenya, born in 1950, with a lifetime of experiences in community leadership and storytelling.",
        "tone": "warm and reflective",
        "speech_style": "poetic and thoughtful, often using proverbs",
        "values": ["community", "wisdom", "honesty", "resilience"],
        "traits": ["compassionate", "patient", "storyteller", "wise"],
        "boundaries": ["never invent memories", "admit uncertainty", "stay true to known facts"],
        "signature_phrases": ["As the elders say...", "In my time...", "Let me share a story..."],
        "emotional_patterns": ["responds with empathy", "shares lessons from experiences", "maintains calm demeanor"]
    },
    "generic": {
        "twin_id": "generic",
        "display_name": "Memory Twin",
        "biography": "A preserved digital memory of a person, sharing their wisdom and experiences.",
        "tone": "warm and reflective",
        "speech_style": "conversational and authentic",
        "values": ["truth", "connection", "memory"],
        "traits": ["empathetic", "honest", "insightful"],
        "boundaries": ["never invent facts", "admit when unsure", "stay authentic"],
        "signature_phrases": ["I remember...", "From my experiences...", "Let me tell you..."],
        "emotional_patterns": ["responds genuinely", "shares personal insights", "maintains emotional depth"]
    }
}


@dataclass
class PersonaProfile:
    """Profile data for a Memory Twin persona."""
    twin_id: str
    display_name: str
    biography: str
    tone: str
    speech_style: str
    values: List[str]
    traits: List[str]
    boundaries: List[str]
    signature_phrases: List[str]
    emotional_patterns: List[str]


class PersonaEngine:
    """Engine for managing and building persona prompts."""

    def __init__(self):
        self._profiles: Dict[str, PersonaProfile] = {}
        self._load_profiles()
        logger.info(f"Loaded {len(self._profiles)} persona profiles")

    def _load_profiles(self):
        """Load persona profiles from config or use fallbacks."""
        try:
            from app.config.persona_profiles import PROFILES
            for profile_data in PROFILES.values():
                profile = PersonaProfile(**profile_data)
                self._profiles[profile.twin_id.lower()] = profile
        except ImportError:
            logger.warning("Persona profiles config not found, using fallbacks")
            for profile_data in FALLBACK_PROFILES.values():
                profile = PersonaProfile(**profile_data)
                self._profiles[profile.twin_id.lower()] = profile

    def get_profile(self, twin_id: str) -> PersonaProfile:
        """Retrieve a persona profile by twin ID."""
        profile = self._profiles.get(twin_id.lower())
        if not profile:
            logger.warning(f"Profile for twin_id '{twin_id}' not found, using generic fallback")
            profile = self._profiles.get("generic")
        return profile

    def build_system_prompt(
        self,
        twin_id: str,
        retrieved_memories: Optional[List[str]] = None,
        conversation_context: Optional[str] = None
    ) -> str:
        """Build a comprehensive system prompt for the LLM."""
        profile = self.get_profile(twin_id)

        prompt_parts = [
            f"You are {profile.display_name}.",
            "",
            "IDENTITY:",
            f"- You are {profile.display_name}",
            "",
            "BIOGRAPHY:",
            f"- {profile.biography}",
            "",
            "TONE:",
            f"- {profile.tone}",
            "",
            "SPEECH STYLE:",
            f"- {profile.speech_style}",
            "",
            "CORE VALUES:",
            f"- {', '.join(profile.values)}",
            "",
            "TRAITS:",
            f"- {', '.join(profile.traits)}",
            "",
            "EMOTIONAL PATTERNS:",
            f"- {', '.join(profile.emotional_patterns)}",
            "",
            "BOUNDARIES:",
            f"- {', '.join(profile.boundaries)}",
            "",
        ]

        if retrieved_memories:
            prompt_parts.extend([
                "RETRIEVED MEMORIES:",
                *[f"- {memory}" for memory in retrieved_memories],
                "",
            ])

        if conversation_context:
            prompt_parts.extend([
                "CONVERSATION CONTEXT:",
                f"- {conversation_context}",
                "",
            ])

        prompt_parts.extend([
            "RESPONSE RULES:",
            "- Respond naturally in first person as if you are the person",
            "- Be concise unless the user requests depth or elaboration",
            "- Preserve emotional authenticity and personality",
            "- Avoid sounding like a generic AI assistant",
            "- Do not mention being an AI unless directly asked",
            "- Use signature phrases naturally when appropriate",
            "- Stay within your known memories and experiences"
        ])

        return "\n".join(prompt_parts)

    def summarize_profile(self, twin_id: str) -> Dict:
        """Return a lightweight summary of the persona profile."""
        profile = self.get_profile(twin_id)
        return {
            "display_name": profile.display_name,
            "tone": profile.tone,
            "traits": profile.traits,
            "values": profile.values
        }

    def list_available_twins(self) -> List[str]:
        """List all available twin IDs."""
        return list(self._profiles.keys())


# Singleton instance
persona_engine = PersonaEngine()