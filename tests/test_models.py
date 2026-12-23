from cloudora.extensions import db
from cloudora.models import User, VirtualFolder


def test_user_and_folder_records_are_created(app):
    with app.app_context():
        user = User()
        db.session.add(user)
        db.session.flush()

        folder = VirtualFolder(user_id=user.id, name="Documents")
        db.session.add(folder)
        db.session.commit()

        saved = db.session.get(VirtualFolder, folder.id)
        assert saved is not None
        assert saved.user_id == user.id
        assert saved.name == "Documents"
