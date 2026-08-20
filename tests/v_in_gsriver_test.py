import os
import zipfile

import pytest
import grass.script as gs


@pytest.fixture
def gsriver_zip_fixture(tmp_path):
    """Build a tiny synthetic GSriver-like shapefile zip for offline testing."""
    project = tmp_path / "gsriver_fixture_project"
    gs.create_project(project, epsg=4326)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        gs.write_command(
            "v.in.ascii",
            input="-",
            stdin="1|10|10\n2|11|11\n",
            output="line_pts",
            separator="|",
            env=session.env,
        )
        shp_dir = tmp_path / "shp"
        shp_dir.mkdir()
        shp_path = shp_dir / "GSriver-TEST.shp"
        gs.run_command(
            "v.out.ogr",
            input="line_pts",
            output=str(shp_path),
            format="ESRI_Shapefile",
            env=session.env,
        )

    zip_path = tmp_path / "GSriver-TEST-shp.zip"
    with zipfile.ZipFile(zip_path, "w") as zip_fd:
        for extra in shp_dir.iterdir():
            zip_fd.write(extra, arcname=extra.name)

    return zip_path


def test_import_from_local_zip(tmp_path, gsriver_zip_fixture):
    """v.in.gsriver imports a local zip without attempting a download."""
    project = tmp_path / "gsriver_test_project"
    gs.create_project(project, epsg=4326)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        gs.run_command(
            "v.in.gsriver",
            output="rivers_test",
            continent="africa",
            input=str(gsriver_zip_fixture),
            env=session.env,
        )

        vectors = gs.read_command(
            "g.list", type="vector", mapset=".", env=session.env
        ).split()
        assert "rivers_test" in vectors

        info = gs.vector_info("rivers_test", env=session.env)
        assert info["points"] == 2
