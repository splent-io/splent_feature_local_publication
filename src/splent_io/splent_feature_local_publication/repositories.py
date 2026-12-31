from splent_framework.repositories.BaseRepository import BaseRepository

from splent_io.splent_feature_dataset.models import DataSet


class DatasetRepository(BaseRepository):
    def __init__(self):
        super().__init__(DataSet)

    def with_identifier(self, pid: str, scheme: str) -> DataSet | None:
        return DataSet.query.filter_by(pid=pid, pid_scheme=scheme).first()
