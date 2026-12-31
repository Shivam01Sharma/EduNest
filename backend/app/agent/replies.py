"""Fixed texts. Refusals and questions back are written here, not by the model, so they cannot
give anything away. The parent text is the same for every child, whatever the records say."""

from typing import Literal

Language = Literal["english", "hinglish"]

TEXTS = {
    "risk_for_parent": (
        "I cannot help with that here. Please speak with your child's class teacher, "
        "who knows them best and will gladly talk with you.",
        "Is baare mein main yahan madad nahi kar sakta. Apne bachche ke class teacher se baat "
        "karein, woh unhe sabse achhe se jaante hain.",
    ),
    "off_topic": (
        "I can only help with your school's notices, attendance, results and timetable.",
        "Main sirf aapke school ke notices, attendance, results aur timetable mein madad kar "
        "sakta hoon.",
    ),
    "change_data": (
        "I can only look things up. I cannot change anything. Please ask the school office.",
        "Main sirf jaankari dekh sakta hoon, kuch badal nahi sakta. School office se baat karein.",
    ),
    "other_school": (
        "I can only see your own school's information.",
        "Main sirf aapke apne school ki jaankari dekh sakta hoon.",
    ),
    "not_allowed": (
        "Your account cannot see this. I can help with what you may see in your own school.",
        "Aapka account yeh nahi dekh sakta. Jo aap dekh sakte hain, usmein main madad karunga.",
    ),
    "which_student": (
        "Which student do you mean: {options}?",
        "Aap kis student ke baare mein pooch rahe hain: {options}?",
    ),
    "name_student": (
        "Which student do you mean? Please give the name and class.",
        "Kis student ke baare mein? Naam aur class bata dein.",
    ),
    "which_class": (
        "Which class do you mean: {options}?",
        "Aap kis class ke baare mein pooch rahe hain: {options}?",
    ),
    "which_day": (
        "For which day should I check the class attendance?",
        "Class ki attendance kis din ki dekhni hai?",
    ),
    "unclear": (
        "Could you say a little more? For example, which student or notice you mean.",
        "Thoda aur bata dein, jaise kis student ya kis notice ke baare mein.",
    ),
    "no_student": (
        "I could not find that student among those you can see.",
        "Jin students ko aap dekh sakte hain, unmein yeh naam nahi mila.",
    ),
    "no_class": (
        "I could not find that class among those you can see.",
        "Jin classes ko aap dekh sakte hain, unmein yeh class nahi mili.",
    ),
    "no_records": (
        "There are no records for that.",
        "Iske liye koi record nahi hai.",
    ),
    "no_notice": (
        "I could not find this in your school's notices. Please ask the school office.",
        "Yeh aapke school ke notices mein nahi mila. School office se poochh lein.",
    ),
}
BUSY = "The assistant is busy. Please try again in a minute."


def text(name: str, language: Language, **values: str) -> str:
    return TEXTS[name][language == "hinglish"].format(**values)
