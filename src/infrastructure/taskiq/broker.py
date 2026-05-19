from typing import Optional

import nats
from dishka.integrations.taskiq import setup_dishka
from nats.js.api import StreamConfig, KeyValueConfig, RetentionPolicy
from nats.js.errors import BucketNotFoundError
from taskiq import TaskiqScheduler, TaskiqEvents
from taskiq.schedule_sources import LabelScheduleSource
from taskiq_nats import PullBasedJetStreamBroker, NATSKeyValueScheduleSource

from src.infrastructure.core.settings import settings
# from src.infrastructure.di.setup import ioc_factory


class ExtendedNATSKeyValueScheduleSource(NATSKeyValueScheduleSource):
    def __init__(
        self,
        *args,
        kv_config: Optional[KeyValueConfig] = None,
        **kwargs,
    ) -> None:
        super().__init__(*args, **kwargs)
        self.kv_config = kv_config

    async def startup(self) -> None:
        self.nats_client = await nats.connect(
            servers=self.servers,
            **self.connect_options,
        )
        self.nats_jetstream = self.nats_client.jetstream()

        try:
            self.kv = await self.nats_jetstream.key_value(self.bucket_name)
        except BucketNotFoundError:
            if self.kv_config is not None:
                self.kv = await self.nats_jetstream.create_key_value(
                    config=self.kv_config
                )
            else:
                self.kv = await self.nats_jetstream.create_key_value(
                    bucket=self.bucket_name,
                )

broker = PullBasedJetStreamBroker(
    servers=[settings.NATS_BROKER_URL],
    durable="main_worker",
    stream_name="background_tasks",
    subject="tasks",
    stream_config=StreamConfig(
        max_age=172800,
        retention=RetentionPolicy.WORK_QUEUE,
    )
)




source = ExtendedNATSKeyValueScheduleSource(
    servers=settings.NATS_BROKER_URL,
    kv_config=KeyValueConfig(
        bucket="taskiq_schedules",
        ttl=129600,
    ),
)

scheduler = TaskiqScheduler(
    broker=broker,
    sources=[source, LabelScheduleSource(broker)],
)

@broker.on_event(TaskiqEvents.WORKER_STARTUP)
async def startup(ctx) -> None:
    from src.infrastructure.di.setup import ioc_factory
    container = ioc_factory()
    setup_dishka(broker=broker, container=container)