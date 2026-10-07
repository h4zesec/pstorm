
#!/usr/bin/env python3

import os
import time
import json
import socket
import argparse
import requests
import threading
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from colorama import Fore

def get_arguments():
	parser = argparse.ArgumentParser()
	parser.add_argument("-u", "--url", required=True, help="Specifies the target URL.")
	parser.add_argument("-w", "--wordlist", required=True, help="/path/to/wordlist:USERNAME")
	parser.add_argument("-H", "--headers", help="{\"User-Agent\": \"USERNAME\", \"Referer\": \"http://example.com\"}")
	parser.add_argument("--only-resolve", action="store_true", help="When set, pstorm will only resolve the domain using DNS and not send a request. (Useful for subdomain enumeration)", dest="only_resolve")
	parser.add_argument("-fip", "--filter-ip", help="Filter IP-Address when using --only-resolve. (Seperated by comma) (Useful for subdomain wildcards).")
	
	parser.add_argument("--workers", help="Specifies the amount of threads to use. Default: 15")
	parser.add_argument("--timeout", help="Timeout a request after a specific amount of time. Default: 10")

	parser.add_argument("-fc", "--filter-code", help="Filter HTTP status code. (Seperated by comma) Default: 404")
	parser.add_argument("-fs", "--filter-size", help="Filter HTTP response size. (Seperated by comma)")

	return parser.parse_args()

args = get_arguments()
if args.workers == None:
	args.workers = 15
else:
	try:
		args.workers = int(args.workers)
	except:
		exit("Since when do we use a string to define the amount of threads to use fuckass genius.")

if args.timeout == None:
	args.timeout = 10
else:
	try:
		args.timeout = int(args.timeout)
	except:
		exit("WTF bro? Enter a valid number for timeout")

if not "http://" in args.url and not "https://" in args.url:
	exit("HTTP? HTTPs? What do I use, hmm..... Fuck you.")

try:
	keyword = args.wordlist.split(":")[1]
	wordlist = args.wordlist.split(":")[0]
except IndexError:
	exit("Invalid -w format dumb fuck.")

if not os.path.exists(wordlist):
	exit("This wordlist doesnt exist dumbass.")

if args.filter_code == None:
	filtercodes = [404]
else:
	filtercodes = []
	try:
		for code in args.filter_code.split(","):
			filtercodes.append(int(code))
	except:
		exit("Invalid -fc format fuck ass dude.")

filtersizes = []
if args.filter_size != None:
	try:
		for size in args.filter_size.split(","):
			filtersizes.append(int(size))
	except:
		exit("Invalid -fs format fuck ass bastard.")

filterips = []
if args.filter_ip != None:
	if not args.only_resolve:
		exit("Argument -fip can only be used when --only-resolve is set.")
 
	for ip in args.filter_ip.split(","):
		if len(ip.split(".")) != 4:
			exit("You gave an invalid IP you retard.")

		filterips.append(ip)

wordlist_fp = open(wordlist, "r")
values = wordlist_fp.read().split("\n")
wordlist_fp.close()

total = len(values)
left = total
errors = 0

if args.headers != None:
	headers = json.loads(args.headers)
else:
	headers = {}

def check(value):
	global left, errors, headers

	fuzzed_url = args.url.replace(keyword, value)
	fuzzed_headers = {}
	if headers != {}:
		for header in list(headers.keys()):
			fuzzed_headers[header.replace(keyword, value)] = headers[header].replace(keyword, value)

	if args.only_resolve:
		netloc = urlparse(fuzzed_url).netloc

		try:
			ip = socket.gethostbyname(netloc)
		except socket.gaierror:
			errors += 1
			left -= 1
			return

		left -= 1

		if ip in filterips:
			return

		print("[" + str(datetime.now().strftime("%H:%M:%S")) + "][INFO] :: DNS A " + str(ip) + " :: " + Fore.LIGHTYELLOW_EX + netloc + Fore.RESET + " " * 10)
		return

	try:
		resp = requests.get(fuzzed_url, headers=fuzzed_headers, timeout=args.timeout, allow_redirects=False)
	except:
		left -= 1
		errors += 1
		return

	left -= 1

	if resp.status_code in filtercodes:
		return

	if len(resp.content) in filtersizes:
		return

	print("[" + str(datetime.now().strftime("%H:%M:%S")) + "][INFO] :: HTTP " + str(resp.status_code) + " :: " + Fore.LIGHTYELLOW_EX + value + Fore.RESET +  "  size: " + str(len(resp.content)) + " bytes")

print(r"""            _                       
  _ __  ___| |_ ___  _ __ _ __ ___  
 | '_ \/ __| __/ _ \| '__| '_ ` _ \ 
 | |_) \__ \ || (_) | |  | | | | | |
 | .__/|___/\__\___/|_|  |_| |_| |_|
 |_|
""")

def thread():
	with ThreadPoolExecutor(max_workers=args.workers) as executor:
		executor.map(check, values)
threading.Thread(target=thread).start()

last_left = left
while left > 0:
	new_left = left
	print(":: Fuzzing... " + str(total - left) + " / " + str(total) + " - " + str(last_left - new_left) + " req/s - " + str(errors) + " errors" + " " * 6, end="\r")
	time.sleep(1)
	last_left = new_left

print("Done. " + " " * (20 + len(str(total)) * 4))
