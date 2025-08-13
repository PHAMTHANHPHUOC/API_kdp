Eoffice Newmoon
===============


Basic Commands
--------------

* To run Django Development Server::

	sudo docker compose -f deploy/local/web.yml up --build
	
* To run Django manage.py commands::

	sudo docker compose -f deploy/local/web.yml run --rm django python manage.py <command>
	
* To run Django scripts located in the 'scripts' directory::

	sudo docker compose -f deploy/local/web.yml run --rm django python manage.py runscript <script filename>

Some useful commands
--------------------
* Run Django shell::

    sudo docker compose -f deploy/local/web.yml run --rm django python manage.py shell_plus

* To check for running celery tasks::

    sudo docker compose -f deploy/local/web.yml run --rm django python manage.py runscript check_running_tasks

* To check for queued celery tasks::

    sudo docker compose -f deploy/local/web.yml run --rm django python manage.py runscript check_queued_tasks

Restoring the backup database
-----------------------

* Download the backup data from this link (you might need permission to access it)::

    https://drive.google.com/file/d/1vz_M4s6MefU41dMTl-rigXMJNzajfXAM/view?usp=sharing

* First off, stop all running containers::

    sudo docker compose -f deploy/local/web.yml stop

* Start up Postgres service first to avoid session conflict with Django::

    sudo docker compose -f deploy/local/web.yml up postgres

* Restore the database (it might take a few minutes)::
    
    gunzip -c <backup sql file> | docker exec -i newmoon_local_postgres psql -U kdp_user -d kdp -e --set ON_ERROR_STOP=off

Collecting static files
-----------------------

* Make sure Node.js and npm is installed::

    node --version
    npm --version

* To install JS libraries, run::

    npm install --production

* Run the Development Server::

    sudo docker compose -f deploy/local/web.yml up --build

* Locate the base.py file, uncomment this line to enable the static directory but don't commit it into the code::

    # STATIC_ROOT = BASE_DIR / "staticfiles"

* Collect the static files::

    sudo docker compose -f deploy/local/web.yml run --rm django python manage.py collectstatic

Sync MongoDB Cache
-----------------------

* Sync ASIN Cache::

    sudo docker compose -f deploy/local/web.yml run --rm django python manage.py runscript cache_asin

* Sync Amazon Product ID Cache::

    sudo docker compose -f deploy/local/web.yml run --rm django python manage.py runscript cache_amazon_product_id

Backing up and subsetting database
----------------------------------
* Access the postgres terminal::

    sudo docker exec -it newmoon_local_postgres /bin/bash

* To backup the database, run::

    backup.sh

* To restore the database from a backup zip file located inside the backups directory in the container, run::

    restore.sh <filename>

* To subset the database, run (specifying a cutoff date with the format YYYY-MM-DD, for example: subset.sh 2023-12-31)::

    subset.sh <YYYY-MM-DD>

* To restore the database subset from a backup zip file located inside the backups directory in the container, run::

    restore_subset.sh <filename> 

Thanks
--------------
Happy Coding! - TheNewMoon
