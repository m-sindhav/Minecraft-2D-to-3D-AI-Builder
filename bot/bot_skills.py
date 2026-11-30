from bot.models import MinecraftBuild
import time


def place_block(bot, block_type, x, y, z, direction=False):
    valid_directions = {"north", "south", "east", "west"}

    if direction in valid_directions:
        command = f"/setblock {x} {y} {z} {block_type}[facing={direction}]"
    else:
        command = f"/setblock {x} {y} {z} {block_type}"

    bot.chat(command)


def fill_blocks(bot, block_type, x1, y1, z1, x2, y2, z2):
    command = f"/fill {x1} {y1} {z1} {x2} {y2} {z2} {block_type}"
    bot.chat(command)


def build_from_json(bot, json_data):
    pos = bot.entity.position

    base_x = int(pos.x)
    base_y = int(pos.y)
    base_z = int(pos.z)

    minecraft_build = MinecraftBuild.model_validate(json_data)

    operations = 0

    # No big fills: place everything steadily
    for i, block in enumerate(minecraft_build.blocks):
        direction = getattr(block, "facing", False)

        place_block(
            bot,
            block.block_type,
            block.x + base_x,
            block.y + base_y,
            block.z + base_z,
            direction,
        )

        operations += 1
        time.sleep(0.008)

        if i % 100 == 0 and i != 0:
            print(f"Placed {i} blocks, cooling down...")
            time.sleep(0.25)

    return operations