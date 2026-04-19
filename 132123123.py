import requests
import json

WEBHOOK_URL = "https://discord.com/api/webhooks/1495055657273921566/rMIttN828-RfuPeWMOJ2EYCBmQHVlSpNnv96U9HixND5NfxY6e0oUKYUh7LtSuwIdvQL"
MESSAGE_ID = "1495055994420592750"

payload = {
    "username": "SH | Набор",
    "content": "@everyone @here",
    "allowed_mentions": {
        "parse": ["everyone"]
    },
    "embeds": [
        {
            "author": {
                "name": "CLNX SH",
                "url": "https://discord.gg/shclan",
                "icon_url": "https://cdn.discordapp.com/icons/1287197183954784296/a_c309957ad6d70a0653be660713298164.webp"
            },
            "color": 0x8200FF,
            "image": {
                "url": "https://cdn.discordapp.com/attachments/1492975070044360765/1495053097393983670/SH.png?ex=69e4d833&is=69e386b3&hm=26df657f8fdda7ffa69cf472930c1c67c2b36d57f4540c8f7ba6fb673821e968&"
            }
        },
        {
            "author": {
                "name": "! ЧСВ | Aswyshka",
                "url": "https://discordapp.com/users/1105559182624694393",
                "icon_url": "https://cdn.discordapp.com/attachments/1492975070044360765/1495054206149722413/image.png?ex=69e4d93b&is=69e387bb&hm=4abd0f77a94a6b804380faa96cd1802240392d628301e2a2a4bcee67e6c7a7db&"
            },
            "color": 0x8200FF,
            "description": (
                "╭─────────────────────╮\n"
                "ㅤㅤ**✦ НАБОР В КЛАН SH ✦**\n"
                "╰─────────────────────╯\n\n"
                "> **Идет набор в состав SH.**\n"
                "> Нам нужны не просто игроки, а люди, которые умеют\n"
                "> **играть в команде, слушать коллы и давать результат на вайпе.**\n\n"
                "══════════════════\n\n"
                "### **✦ Кого мы ищем:**\n\n"
                "> **• Возраст:** 16+ *(с минимальными исключениями)*\n"
                "> **• Часы:** 4000+ *(с минимальными исключениями)*\n"
                "> **• Онлайн:** минимум 8 часов в день\n"
                "> **• Активность:** стабильное участие на вайпах\n"
                "> **• Микрофон:** хороший, без помех\n"
                "> **• Дисциплина:** без флуда, с умением слушать колл\n"
                "> **• Адекватность:** нормальная реакция на критику\n"
                "> **• Скилл:** 40 FFA AKA / 50 R2 Combat\n\n"
                "══════════════════\n\n"
                "### **✦ Что для нас важно:**\n\n"
                "> ・Дисциплина в игре и голосе\n"
                "> ・Понимание командной игры\n"
                "> ・Выполнение коллов без лишних вопросов\n"
                "> ・Хороший онлайн и реальное желание играть\n"
                "> ・Уважение к составу и общему результату\n\n"
                "══════════════════\n\n"
                "### **✦ Что ты получаешь:**\n\n"
                "> ・Организованную игру\n"
                "> ・Сильный и активный состав\n"
                "> ・Постоянную движуху на вайпах\n"
                "> ・Команду, которая играет на результат, а не для вида\n\n"
                "══════════════════\n\n"
                "### **✦ Готов влететь в состав SH?**\n\n"
                "> **Discord:** https://discord.gg/shclan\n"
                "> **Discord:** https://discord.gg/shclan\n"
                "> **Discord:** https://discord.gg/shclan\n\n"
                "**Залетай и подавай заявку.**\n"
                "**Нужны только те, кто действительно соответствует требованиям.**\n\n"
                "@everyone"
            ),
            "footer": {
                "text": "ㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤSH Clan Recruitment"
            }
        }
    ],
    "components": [
        {
            "type": 1,
            "components": [
                {
                    "type": 2,
                    "style": 5,
                    "label": "「 Вступить в SH 」",
                    "url": "https://discord.gg/shclan"
                },
                {
                    "type": 2,
                    "style": 5,
                    "label": "「 𝗱𝗶𝘀𝗰𝗼𝗿𝗱.𝗴𝗴/𝘀𝗵𝗰𝗹𝗮𝗻 」",
                    "url": "https://discord.gg/shclan"
                }
            ]
        }
    ]
}

edit_url = f"{WEBHOOK_URL}/messages/{MESSAGE_ID}?with_components=true"

response = requests.patch(
    edit_url,
    headers={"Content-Type": "application/json"},
    data=json.dumps(payload)
)

print("Status:", response.status_code)
print("Response:", response.text)