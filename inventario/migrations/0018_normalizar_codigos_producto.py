import re
import uuid

from django.db import migrations


def normalizar_codigos_producto(apps, schema_editor):
    Producto = apps.get_model("inventario", "Producto")
    database = schema_editor.connection.alias
    productos = list(
        Producto.objects.using(database).order_by("pk").values_list("pk", "codigo")
    )
    codigos_normalizados = [codigo.strip().upper() for _, codigo in productos]
    codigos_reservados = set(codigos_normalizados)
    codigos_asignados = set()
    numeros = [
        int(coincidencia.group(1))
        for codigo in codigos_normalizados
        if (coincidencia := re.fullmatch(r"PROD-(\d+)", codigo))
    ]
    siguiente = max(numeros, default=0) + 1
    codigos_finales = []

    for codigo in codigos_normalizados:
        if codigo in codigos_asignados:
            while True:
                candidato = f"PROD-{siguiente:03d}"
                siguiente += 1
                if candidato not in codigos_reservados:
                    break
            codigo = candidato
            codigos_reservados.add(codigo)
        codigos_asignados.add(codigo)
        codigos_finales.append(codigo)

    for pk, _ in productos:
        Producto.objects.using(database).filter(pk=pk).update(
            codigo=f"TMP-{uuid.uuid4().hex}"
        )

    for (pk, _), codigo in zip(productos, codigos_finales):
        Producto.objects.using(database).filter(pk=pk).update(codigo=codigo)


class Migration(migrations.Migration):

    dependencies = [
        ("inventario", "0017_unique_movement_submission_keys"),
    ]

    operations = [
        migrations.RunPython(
            normalizar_codigos_producto,
            migrations.RunPython.noop,
        ),
    ]
