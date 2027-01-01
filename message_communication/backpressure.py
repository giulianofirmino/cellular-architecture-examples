# context: asyncio, buffer, sub
# [book]
while True:
    space = 100 - len(buffer)
    if space > 0:
        buffer.extend(await sub.fetch(min(space, 10)))
    else:
        await asyncio.sleep(0.1)
# [/book]
