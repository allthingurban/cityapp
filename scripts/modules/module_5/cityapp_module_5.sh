#! /bin/bash
. ~/cityapp/scripts/shared/functions.sh

# version 1.0
# CityApp module for Large Dense Villages identification
# 2026. June 6.

cd ~/cityapp

MODULES=~/cityapp/scripts/modules
MODULE=~/cityapp/scripts/modules/module_5
MODULE_NAME=module_5
VARIABLES=~/cityapp/scripts/shared/variables
BROWSER=~/cityapp/data_from_browser
LANGUAGE=$(cat ~/cityapp/scripts/shared/variables/lang)
MESSAGE_SENT=~/cityapp/data_to_client

Running_Check start

# Clean up previous messages
rm -f $MESSAGE_SENT/*
rm -f $BROWSER/*

# Prompt user for state selection
Send_Message m 1 module_5.1 question actions [\"Ok\",\"Cancel\"]
Request

# Parse the response parameters separated by semicolon
IFS=";" read -r -a request_array <<< "$REQUEST_CONTENT"

case "${request_array[0]}" in
    "ok"|"Ok"|"OK")
        STATE_LGD_CODE="${request_array[1]}"
        FILE_NAME="${request_array[2]}"
        ;;
    "cancel"|"Cancel"|"CANCEL")
        Running_Check stop
        Close_Process
        exit
        ;;
esac

# Execute the python analysis script
~/cityapp/pycityapp/bin/python3 ~/cityapp/scripts/modules/module_5/cityapp_module5.py $STATE_LGD_CODE $FILE_NAME

# Send download message and wait for click acknowledgement
until [ "$REQUEST_CONTENT" == "downloaded" ]; do
    rm -f $MESSAGE_SENT/*.message
    Send_Message m 2 module_5.2 question actions [\"Ok\ Cancel\"]
    Request
done

Running_Check stop
Close_Process
exit
