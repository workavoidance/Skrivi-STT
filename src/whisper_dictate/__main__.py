import sys

if __name__ == "__main__":
    if "--portable-check" in sys.argv:
        from whisper_dictate.portable_check import main
        sys.exit(main())
    else:
        from whisper_dictate.main import main
        main()
