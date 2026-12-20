# RabbitMQ de traslados en R7 DEV

El overlay de backend DEV instala una réplica de RabbitMQ en r7-dev. Solo el pod con etiqueta app=backend de ese namespace debe conectar por AMQP al servicio interno r7-rabbitmq, puerto 5672. No se habilitó consola web ni NodePort. El servicio antiguo en default es independiente.

## Instalación y recuperación

En una instalación nueva, verificar el contexto de kubectl y el namespace r7-dev. Antes de sincronizar el overlay, ejecutar `python3 docs/bootstrap-rabbitmq-dev.py` en un entorno administrativo confiable. El script crea dos Secrets sin imprimir el URI ni escribirlo en disco. El usuario solo tiene permisos de colas de traslados en el vhost transfers. No ejecutar sobre una instalación existente. Conservar ambos Secrets en el respaldo seguro del clúster. Si falta uno, restaurar el par original antes de recrear los pods.

El PVC data-r7-rabbitmq-0 conserva la información al recrear el pod. Es local al nodo y no ofrece redundancia ante pérdida del disco o de la instancia. No borrar el PVC al revertir una versión. La clase local-path usa el disco raíz y los 2 GiB solicitados no imponen una cuota física. Se configuró una alarma de disco en 19 GiB libres, una alarma de memoria en 256 MiB y un máximo por cola de 2.000 mensajes o 32 MiB con rechazo de nuevas publicaciones. El contenedor tiene límites de 512 MiB y 500m de CPU.

## Verificación

    kubectl -n r7-dev get pod r7-rabbitmq-0
    kubectl -n r7-dev top pod r7-rabbitmq-0
    kubectl -n r7-dev get pvc data-r7-rabbitmq-0
    kubectl -n r7-dev exec r7-rabbitmq-0 -- rabbitmqctl list_queues -p transfers name consumers messages_ready messages_unacknowledged
    kubectl -n r7-dev exec r7-rabbitmq-0 -- rabbitmq-diagnostics alarms

Las dos colas principales deben tener un consumidor cada una. Revisar las colas .failed antes de reintentar. Después de una caída del broker, el worker intenta reconectar al recibir el próximo aviso. Si quedan mensajes pendientes sin consumidores, comprobar la salud del broker y reiniciar solo el deployment backend de r7-dev mediante un despliegue gradual. No consumir documentos de Rimet para probar la conexión, porque el GET puede marcarlos como procesados.

Para revertir la conexión, primero detener los avisos, comprobar los mensajes pendientes y verificar el destino previo de backend-secrets. El destino anterior dependía de un túnel local. Revertir solo el cambio del secretKeyRef de RABBITMQ_URL en el overlay DEV y verificar el despliegue en Argo CD. Mantener el StatefulSet y el PVC hasta completar la conciliación.
