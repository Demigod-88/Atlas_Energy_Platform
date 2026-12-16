"""Create the Atlas M4 Kafka topics idempotently."""

import os

from confluent_kafka.admin import AdminClient, NewTopic
from confluent_kafka.error import KafkaError, KafkaException

TOPICS = (
    "atlas.wellops.phase_execution",
    "atlas.wellops.daily_report",
    "atlas.wellops.npt_event",
    "atlas.cmms.work_orders",
    "atlas.scada.well_sensors",
    "atlas.scada.rig_engine_sensors",
    "atlas.alerts",
    "atlas.dlq",
)


def main() -> None:
    bootstrap = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:29092")
    admin = AdminClient({"bootstrap.servers": bootstrap})
    futures = admin.create_topics(
        [NewTopic(topic, num_partitions=3, replication_factor=1) for topic in TOPICS]
    )
    for topic, future in futures.items():
        try:
            future.result(30)
            print(f"Created {topic}.")
        except KafkaException as exc:
            if exc.args[0].code() != KafkaError.TOPIC_ALREADY_EXISTS:
                raise
            print(f"{topic} already exists.")


if __name__ == "__main__":
    main()
