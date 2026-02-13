from setuptools import setup, find_packages

setup(
    name="pe-scraper",
    version="1.0.0",
    description="Web scraping tool for PE and real estate sponsor contact information",
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=[
        "requests>=2.31.0",
        "beautifulsoup4>=4.12.0",
        "lxml>=4.9.0",
        "click>=8.1.0",
        "rich>=13.7.0",
        "pydantic>=2.5.0",
        "sqlite-utils>=3.36",
        "pandas>=2.1.0",
        "tqdm>=4.66.0",
        "fake-useragent>=1.4.0",
        "tenacity>=8.2.0",
        "email-validator>=2.1.0",
        "phonenumbers>=8.13.0",
    ],
    entry_points={
        "console_scripts": [
            "pe-scraper=pe_scraper.cli:main",
        ],
    },
)
