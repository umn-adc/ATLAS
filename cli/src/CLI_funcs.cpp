#include "CLI_funcs.h"
#include "CLI/CLI.hpp"
#include "toml.hpp"
#include <iostream>
#include <fstream>

using namespace toml;

struct atlas_config;
table tbl;

namespace subcommands {
    // creates all subcommands and flags via CLI11 tools
    void CLI_setup(CLI::App& atlas) {
        atlas.require_subcommand(1, 1);    // handles the maximum number of subcommands (set to 1)

        // subcommand setup
        CLI::App* init = atlas.add_subcommand("init", "Creates a default config file.");
        CLI::App* config = atlas.add_subcommand("config", "Root for config changes.");

        // flag setup
        bool daemon = false;
        // Uncomment after implementing spawn and fetch_data subcommands
        // spawn->add_flag("-d, -daemonize", daemon, "Creates the process as a daemon."
        //     "Runs seperately from main processes.");
        // fetch_data->add_flag("-d, -daemonize", daemon, "Creates the process as a daemon."
        //     "Runs seperately from main processes.");

    }
    
    // creates/overwrites config file from default_config.toml
    int initialize() {
        std::ifstream default_config("configs/default_config.toml");
        std::ofstream config("configs/config.toml");

        while (default_config) {
            std::string line;
            std::getline(default_config, line);
            config << line << "\n";
        }
            
        default_config.close();
        config.close();
        return 0;
    }

    // parses and validates config file, returns when error was encountered if any
    int configure() {
        try {
            tbl = parse_file("configs/config.toml");
            std::cout << "Config file parsed successfully!\n";
        }
        catch (const toml::parse_error& err){
            std::cout << "Failed to parse " << err.source() << ".\n";
            return -1;
        }

        try {
            struct config_struct {
                std::string_view host = tbl["host"].value_or(""sv);
                int port = tbl["port"].value_or(-1);
                int frontend_port = tbl["frontend_port"].value_or(-1);
                std::string_view path = tbl["path"].value_or(""sv);
                std::string_view data_dir = tbl["data_dir"].value_or(""sv);
                std::string_view strategy_dir = tbl["strategy_dir"].value_or(""sv);
                std::string_view log_dir = tbl["log_dir"].value_or(""sv);
                std::string_view socket_path = tbl["socket_path"].value_or(""sv);
                std::string_view level = tbl["level"].value_or(""sv);
                std::string_view default_working_dir = tbl["default_working_dir"].value_or(""sv);
            };
            std::cout << "Config file validated successfully!\n";
        }
        catch (const toml::parse_error& validate_err) {
            std::cout << "Failed to validate " << validate_err.source() << ".\n";
            return -1;
        }

        return 0;
    }
 
    // daemonize creates a new process from an executable whose PATH is passed as the singular argument
    // the function acts differently depending on whether the OS is Windows-based or POSIX compliant (Linux/Mac)
    #if defined(__unix__) || defined(__unix) || defined(unix) || defined(__APPLE__)
    
        #include <stdio.h>
        #include <sys/stat.h>
        #include <sys/types.h>
        #include <unistd.h>
        #include <spawn.h>

        // uses posix_spawn() for LINUX/MAC systems
        void daemonize(const char* exe) {
            pid_t p;
            pid_t process_id;
            char *const argv[] = {(char*)"filler", NULL};
            p = posix_spawn(&process_id, exe, NULL, NULL, argv, NULL);

            if (!p) {
                perror("Spawn failed.");
                exit(-1);
            }
            exit(0);

            // DOUBLE FORK SYSTEM CURRENTLY NOT FUNCTIONAL WITH MODERN IMPLEMENTATION

            // if (process_id < 0) {       // checks if fork() ran properly
            //     perror("Fork failed.");
            //     exit(1);
            // }

            // if (process_id > 0) {   // kills parent
            //     exit(0);
            // }
            // if (process_id < 0) {   // first child becomes session leader
            //     exit(1);
            // }

            // process_id = fork();    // create second child to avoid reacquiring a terminal
            // if (process_id < 0) {
            //     perror("Fork failed.");
            //     exit(1);
            // }
            // if (process_id > 0) {
            //     exit(0);
            // }


            // umask(002);     // user and group can read/write, others can only read.
            // chdir("/");     // working dir is current dir

            // // redirect standard I/O to allow daemon to act completely separately
            // close(STDIN_FILENO);
            // close(STDOUT_FILENO);
            // close(STDERR_FILENO);
        }
    #elif _WIN32
        
        #include <windows.h>
        #include <stdio.h>
        #include <tchar.h>

        // uses CreateProcess() for Windows systems
        void daemonize(LPCWSTR exe) {   /* exe is the path to the executable to be used
                                        NOTE: include "" around the filepath

            The following is slightly modified code from Microsoft's page linked below:
            https://learn.microsoft.com/en-us/windows/win32/procthread/creating-processes 
            
            Researching the thread method in case it fits out needs better.
            */

            STARTUPINFO si;
            PROCESS_INFORMATION pi;

            ZeroMemory(&si, sizeof(si));
            si.cb = sizeof(si);
            ZeroMemory(&pi, sizeof(pi));

            if (!CreateProcess(exe, NULL, NULL, NULL, TRUE, 0, NULL, NULL, &si, &pi)) {
                printf("CreateProcess failed (%d). \n", GetLastError());
                return;
            }

            CloseHandle(pi.hProcess);
            CloseHandle(pi.hThread);
        }
        
    #endif
}