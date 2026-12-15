"""Outfits from the supplied six-look set, plus the independent seated and guest characters."""
NEW={'heartseeker':'觅心萝莉','star':'星之守护者','crimson':'T1 金克丝','firecracker':'神龙烈焰'}
LABEL={'classic':'蓝发原版','chunky':'大头方块','elf':'圣诞精灵',**NEW,'clove':'Clove'}
HOME={s:('seat' if s=='chunky' else 'stand') for s in LABEL}
MOUNT={'heartseeker':'乘上丘比特之箭','star':'双星伴飞','crimson':'冠军飞翼','firecracker':'乘龙巡游'}
