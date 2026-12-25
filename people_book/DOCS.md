# People Book

## Users

There is no separate login. The app uses the signed-in Home Assistant user, so create one
Home Assistant user per person under **Settings > People**. A shared account shares its data.

Data is stored unencrypted. Other users cannot see it in the app, but anyone with
administrator access to the Home Assistant host or its backups could read the database.

## Moving data from the old HTML file

1. Open the old page where your data is and choose **Save a backup**.
2. Open People Book in Home Assistant and choose **Restore a backup**.

Restoring adds to your list and overwrites people that have the same ID. It never deletes anyone.

## Backups

The database is part of Home Assistant backups. The app stops briefly while a backup is made.
Uninstalling the app can delete its data, so make a backup first.
