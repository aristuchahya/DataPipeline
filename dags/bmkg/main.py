import argparse
import asyncio

def run_engine(**kwargs):
    if kwargs.get("which") == "crawler":
        
        if kwargs.get("mode") == "sikd":
            if kwargs.get("type") == "ingest":
                from controllers.ingest_sikd.base import BaseSikd
                c = BaseSikd(**kwargs)
                asyncio.run(c.main())
        
        if kwargs.get("mode") == "maritim":
            if kwargs.get("type") == "pusher":
                from controllers.maritim.base_crawl import Base
                c = Base(**kwargs)
                asyncio.run(c.pusher())
            
            if kwargs.get("type") == "daily":
                from controllers.maritim.base_crawl import Base
                c = Base(**kwargs)
                asyncio.run(c.main())
            
        if kwargs.get("mode") == "statemet":
            if kwargs.get("type") == "historical":
                from controllers.stamet.daily import Historical
                c = Historical(**kwargs)
                asyncio.run(c.main())
            
            if kwargs.get("type") == "daily":
                from controllers.stamet.daily import Daily
                c = Daily(**kwargs)
                asyncio.run(c.main())
            
            if kwargs.get("type") == "ingest":
                from controllers.ingest_stamet.base import BmkgIng
                c = BmkgIng(**kwargs)
                asyncio.run(c.main())


def main():
    argp = argparse.ArgumentParser()
    argp.add_argument("-c", "--config", dest="config", type=str, default="config.ini")
    argp.add_argument("-s", "--source", dest="source", type=str)
    argp.add_argument("-d", "--destination", dest="destination", type=str)
    argp.add_argument("-i", "--input", dest="input", type=str)
    argp.add_argument("-o", "--output", dest="output", type=str)
    argp.add_argument("--bootstrap-servers", dest="bootstrap_servers", type=str)
    argp.add_argument("--beanstalk-host", dest="beanstalk_host", type=str)
    argp.add_argument("--beanstalk-port", dest="beanstalk_port", type=int)

    argp_sub = argp.add_subparsers(title="action", help="-h / --help to see usage")

    argp_crawler = argp_sub.add_parser("crawler")
    argp_crawler.set_defaults(which="crawler")
    argp_crawler.add_argument("--mode", dest="mode", type=str)
    argp_crawler.add_argument("--type", dest="type", type=str)

    args = argp.parse_args()

    run_engine(**vars(args))


if __name__ == "__main__":
    main()
