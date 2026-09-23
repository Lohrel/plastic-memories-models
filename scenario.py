STATE = {
    "npc": {"profession": "farmer", "relationship": -30, "mood": "annoyed",
            "energy_percent": 22, "current_job": "harvest_wheat", "time": "18:40"},
    "player_message": "We need wood, go to work.",
}
QUESTIONS = {
    "compliance": {
        "type": "choice",
        "instructions": "Does the villager do what the player just asked, right now?",
        "criteria": {
            "OBEY": "agrees and starts the task now",
            "REFUSE": "says no",
            "DELAY": "agrees but says not now, later or tomorrow",
            "IGNORE": "says nothing at all and carries on",
        },
    },
    "intent": {
        "type": "choice",
        "instructions": "What work is the player asking the villager to do?",
        "criteria": {
            "CHOP": "cut down trees, gather wood or logs",
            "HARVEST": "farm, harvest crops or wheat",
            "COOK": "cook or bring food",
            "FISH": "catch fish",
            "NONE": "no work is being asked for; small talk",
        },
    },
}
