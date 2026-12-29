from eventfrog import main as fetch_data
from analysis import process_data


def main():
    print("Starting extraction...")
    fetch_data()

    print("Starting processing...")
    process_data()

    print("Pipeline finished.")


if __name__ == "__main__":
    main()