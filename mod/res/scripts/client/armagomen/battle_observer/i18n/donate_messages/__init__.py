# coding=utf-8
from helpers import getClientLanguage

language = getClientLanguage().lower()

__translate = {
    "uk": (
        "Зайшов контент? Підтримай проєкт донатом.",
        "Ростемо завдяки вам. Кожен донат пришвидшує нові випуски.",
        "Дякуємо, що ви з нами. Ваша підтримка - паливо для розвитку.",
        "Хочеш більше такого контенту? Будемо вдячні за підтримку.",
        "Створюємо якісний продукт для вас. Підтримайте наш розвиток."
    ),
    "ru": (
        "Зашел контент? Поддержи проект донатом.",
        "Растем благодаря вам. Каждый донат ускоряет новые выпуски.",
        "Спасибо, что вы с нами. Ваша поддержка - топливо для развития.",
        "Хочешь больше такого контента? Будем благодарны за поддержку.",
        "Создаем качественный продукт для вас. Поддержите наше развитие."
    ),
    "pl": (
        "Podoba się? Wesprzyj projekt donacją.",
        "Rośniemy dzięki Wam. Każde wsparcie przyspiesza nowe materiały.",
        "Dzięki, że jesteście. Wasze wsparcie to paliwo do rozwoju.",
        "Chcesz więcej takich treści? Będziemy wdzięczni za wsparcie.",
        "Tworzymy dla Was. Pomóż nam dalej rozwijać ten projekt."
    ),
    "de": (
        "Gefällt dir der Content? Unterstütze das Projekt mit einer Spende.",
        "Wir wachsen dank euch. Jeder Support bringt neue Inhalte schneller.",
        "Danke, dass ihr dabei seid. Euer Support treibt uns voran.",
        "Willst du mehr davon? Wir freuen uns über deine Unterstützung.",
        "Wir liefern Qualität für euch. Hilf uns, weiterzuwachsen."
    ),
    "en": (
        "Enjoying the content? Support the project with a donation.",
        "We grow thanks to you. Every donation speeds up new releases.",
        "Thanks for being here. Your support fuels our growth.",
        "Want more content like this? We appreciate your support.",
        "Built for you. Help us keep this project moving forward."
    )
}

MESSAGES = __translate.get(language, __translate["en"])
