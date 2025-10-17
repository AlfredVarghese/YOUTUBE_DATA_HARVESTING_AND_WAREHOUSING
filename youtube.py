from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import time
import pandas as pd
import streamlit as st
import pymongo
import psycopg2


def Api_connect(): 
    Api_Id="AIzaSyCtQRDyox_9N7k70M9JKBI04twurgUlT3o"


    api_service_name="youtube"
    api_version="v3"

    service_bot=build(api_service_name,api_version,developerKey=Api_Id)

    return service_bot

youtube=Api_connect()

def get_channel_info(channel_id):
    try:    
        request=youtube.channels().list(
                        part="snippet,ContentDetails,statistics",
                        id=channel_id
        )
        response=request.execute()

        for i in response['items']:
            data=dict(Channel_Name=i["snippet"]["title"],
                    
                    Channel_Id=i["id"],
                    Subscribers=i['statistics']['subscriberCount'],
                    Views=i["statistics"]["viewCount"],
                    Total_Videos=i["statistics"]["videoCount"],
                    Channel_Description=i["snippet"]["description"],
                    Playlist_Id=i["contentDetails"]["relatedPlaylists"]["uploads"])
        return data
    except HttpError as e:
        if e.resp.status == 403 and 'quotaExceeded' in str(e):
            st.error("API quota exceeded. Please wait or check your API quota.")
            # Optionally wait and retry after some delay
            time.sleep(3600)  # Wait for 1 hour before retrying
            return None
        else:
            st.error(f"An error occurred: {e}")
            return None

def get_videos_ids(channel_id):
    video_ids = []
    response = youtube.channels().list(id=channel_id, part='contentDetails').execute()
    Playlist_Id = response['items'][0]['contentDetails']['relatedPlaylists']['uploads']

    next_page_token = None

    while True:
        response1 = youtube.playlistItems().list(
            part='snippet',
            playlistId=Playlist_Id,
            maxResults=50,
            pageToken=next_page_token).execute()

        for i in range(len(response1['items'])):
            video_ids.append(response1['items'][i]['snippet']['resourceId']['videoId'])

        next_page_token = response1.get('nextPageToken')

        if next_page_token is None:
            break

    return video_ids  

def get_video_info(video_ids):
    video_data=[]
    for video_id in video_ids:
        request=youtube.videos().list(
            part="snippet,ContentDetails,statistics",
            id=video_id
        )
        response=request.execute()

        for item in response["items"]:
            data=dict(Channel_Name=item['snippet']['channelTitle'],
                    Channel_Id=item['snippet']['channelId'],
                    Video_Id=item['id'],
                    Title=item['snippet']['title'],
                    Tags=item['snippet'].get('tags'),
                    Thumbnail=item['snippet']['thumbnails']['default']['url'],
                    Description=item['snippet'].get('description'),
                    Published_Date=item['snippet']['publishedAt'],
                    Duration=item['contentDetails']['duration'],
                    Views=item['statistics'].get('viewCount'),
                    Likes=item['statistics'].get('likeCount'),
                    Comments=item['statistics'].get('commentCount'),
                    Favorite_Count=item['statistics']['favoriteCount'],
                    Definition=item['contentDetails']['definition'],
                    Caption_Status=item['contentDetails']['caption']
                    )
            video_data.append(data)    
    return video_data


def get_comment_info(video_ids):
    Comment_data=[]
    try:
        for video_id in video_ids:
            request=youtube.commentThreads().list(
                part="snippet",
                videoId=video_id,
                maxResults=50
            )
            response=request.execute()

            for item in response['items']:
                data=dict(Comment_Id=item['snippet']['topLevelComment']['id'],
                        Video_Id=item['snippet']['topLevelComment']['snippet']['videoId'],
                        Comment_Text=item['snippet']['topLevelComment']['snippet']['textDisplay'],
                        Comment_Author=item['snippet']['topLevelComment']['snippet']['authorDisplayName'],
                        Comment_Published=item['snippet']['topLevelComment']['snippet']['publishedAt'])
                
                Comment_data.append(data)
                
    except:
        pass
    return Comment_data


def get_playlist_details(channel_id):
        next_page_token=None
        All_data=[]
        while True:
                request=youtube.playlists().list(
                        part='snippet,contentDetails',
                        channelId=channel_id,
                        maxResults=50,
                        pageToken=next_page_token
                )
                response=request.execute()

                for item in response['items']:
                        data=dict(Playlist_Id=item['id'],
                                Title=item['snippet']['title'],
                                Channel_Id=item['snippet']['channelId'],
                                Channel_Name=item['snippet']['channelTitle'],
                                PublishedAt=item['snippet']['publishedAt'],
                                Video_Count=item['contentDetails']['itemCount'])
                        All_data.append(data)

                next_page_token=response.get('nextPageToken')
                if next_page_token is None:
                        break
        return All_data


client=pymongo.MongoClient("mongodb+srv://mydb:alfred123@alfred.e30e3zr.mongodb.net/?retryWrites=true&w=majority&appName=alfred")
db=client["newdata"]

def channel_details(channel_id):
    ch_details=get_channel_info(channel_id)
    pl_details=get_playlist_details(channel_id)
    vi_ids=get_videos_ids(channel_id)
    vi_details=get_video_info(vi_ids)
    com_details=get_comment_info(vi_ids)

    coll1=db["chanal"]
    coll1.insert_one({"channel_information":ch_details,"playlist_information":pl_details,
                      "video_information":vi_details,"comment_information":com_details})
    
    return "upload completed successfully"


def channels_table():
    mydb=psycopg2.connect(host="localhost",
                        user="postgres",
                        password="Alfred@123#",
                        database="you",
                        port="5432")
    cursor=mydb.cursor()

    drop_query='''drop table if exists channels'''
    cursor.execute(drop_query)
    mydb.commit()

    try:
        create_query='''create table if not exists channels(Channel_Name varchar(100),
                                                            Channel_Id varchar(80) primary key,
                                                            Subscribers bigint,
                                                            Views bigint,
                                                            Total_Videos int,
                                                            Channel_Description text,
                                                            Playlist_Id varchar(80))'''
        cursor.execute(create_query)
        mydb.commit()

    except:
        print("Channels table already created")

    channelist=[]
    db=client["newdata"]
    coll1=db["chanal"]
    for ch_data in coll1.find({},{"_id":0,"channel_information":1}):
        channelist.append(ch_data["channel_information"])
    df=pd.DataFrame(channelist)


    for index,row in df.iterrows():
        insert_query='''insert into channels(Channel_Name ,
                                            Channel_Id,
                                            Subscribers,
                                            Views,
                                            Total_Videos,
                                            Channel_Description,
                                            Playlist_Id)
                                            
                                            values(%s,%s,%s,%s,%s,%s,%s)'''
        values=(row['Channel_Name'],
                row['Channel_Id'],
                row['Subscribers'],
                row['Views'],
                row['Total_Videos'],
                row['Channel_Description'],
                row['Playlist_Id'])

        try:
            cursor.execute(insert_query,values)
            mydb.commit()

        except:
            print("Channel values are already inserted")



def playlist_table():
    mydb=psycopg2.connect(host="localhost",
                        user="postgres",
                        password="Alfred@123#",
                        database="you",
                        port="5432")
    cursor=mydb.cursor()

    drop_query='''drop table if exists playlists'''
    cursor.execute(drop_query)
    mydb.commit()


    create_query='''create table if not exists playlists(Playlist_Id varchar(100) primary key,
                                                        Title varchar(100),
                                                        Channel_Id varchar(100),
                                                        Channel_Name varchar(100),
                                                        PublishedAt timestamp,
                                                        Video_Count int
                                                        )'''

    cursor.execute(create_query)
    mydb.commit()

    pl_list=[]
    db=client["newdata"]
    coll1=db["chanal"]
    for pl_data in coll1.find({},{"_id":0,"playlist_information":1}):
        for i in range(len(pl_data["playlist_information"])):
                    pl_list.append(pl_data["playlist_information"][i])
    df1=pd.DataFrame(pl_list)

    for index,row in df1.iterrows():
        insert_query='''insert into playlists(Playlist_Id,
                                            Title,
                                            Channel_Id,
                                            Channel_Name,
                                            PublishedAt,
                                            Video_Count
                                            )
                                            
                                            values(%s,%s,%s,%s,%s,%s)'''
        
        values=(row['Playlist_Id'],
                row['Title'],
                row['Channel_Id'],
                row['Channel_Name'],
                row['PublishedAt'],
                row['Video_Count']
                )

        
        cursor.execute(insert_query,values)
        mydb.commit()


def videos_table():
       
    mydb=psycopg2.connect(host="localhost",
                    user="postgres",
                    password="Alfred@123#",
                    database="you",
                    port="5432")
    cursor=mydb.cursor()

    drop_query='''drop table if exists videos'''
    cursor.execute(drop_query)
    mydb.commit()


    create_query='''create table if not exists videos(Channel_Name varchar(100),
                                                Channel_Id varchar(100),
                                                Video_Id varchar(30) primary key,
                                                Title varchar(150),
                                                Tags text,
                                                Thumbnail varchar(200),
                                                Description text,
                                                Published_Date timestamp,
                                                Duration interval,
                                                Views bigint,
                                                Likes bigint,
                                                Comments int,
                                                Favorite_Count int,
                                                Definition varchar(10),
                                                Caption_Status varchar(50)
                                                    )'''

    cursor.execute(create_query)
    mydb.commit()

    vl_list=[]
    db=client["newdata"]
    coll1=db["chanal"]
    for vl_data in coll1.find({},{"_id":0,"video_information":1}):
           
        for i in range(len(vl_data["video_information"])):
                    vl_list.append(vl_data["video_information"][i])
    df2=pd.DataFrame(vl_list)


    for index,row in df2.iterrows():
        insert_query='''insert into videos(Channel_Name,
                                                Channel_Id,
                                                Video_Id,
                                                Title,
                                                Tags,
                                                Thumbnail,
                                                Description,
                                                Published_Date,
                                                Duration,
                                                Views,
                                                Likes,
                                                Comments,
                                                Favorite_Count,
                                                Definition,
                                                Caption_Status
                                            )
                                            
                                            values(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)'''


        values=(row['Channel_Name'],
                row['Channel_Id'],
                row['Video_Id'],
                row['Title'],
                row['Tags'],
                row['Thumbnail'],
                row['Description'],
                row['Published_Date'],
                row['Duration'],
                row['Views'],
                row['Likes'],
                row['Comments'],
                row['Favorite_Count'],
                row['Definition'],
                row['Caption_Status']
                )

        
        cursor.execute(insert_query,values)
        mydb.commit()



def comments_table():
    mydb = psycopg2.connect(host="localhost",
                            user="postgres",
                            password="Alfred@123#",
                            database="you",
                            port="5432")
    cursor = mydb.cursor()

    # Drop the table if it exists
    drop_query = '''DROP TABLE IF EXISTS comments'''
    cursor.execute(drop_query)
    mydb.commit()

    # Create the comments table
    create_query = '''CREATE TABLE IF NOT EXISTS comments(
                        Comment_Id VARCHAR(100) PRIMARY KEY,
                        Video_Id VARCHAR(50),
                        Comment_Text TEXT,
                        Comment_Author VARCHAR(150),
                        Comment_Published TIMESTAMP)'''
    cursor.execute(create_query)
    mydb.commit()

    # Fetch comment data from MongoDB
    cl_list = []
    db = client["newdata"]
    coll1 = db["chanal"]
    for cl_data in coll1.find({}, {"_id": 0, "comment_information": 1}):
        for i in range(len(cl_data["comment_information"])):
            cl_list.append(cl_data["comment_information"][i])
    df3 = pd.DataFrame(cl_list)

    # Insert data into PostgreSQL
    for index, row in df3.iterrows():
        insert_query = '''INSERT INTO comments(Comment_Id, Video_Id, Comment_Text, Comment_Author, Comment_Published)
                          VALUES(%s, %s, %s, %s, %s)
                          ON CONFLICT (Comment_Id) DO NOTHING'''

        values = (row['Comment_Id'],
                  row['Video_Id'],
                  row['Comment_Text'],
                  row['Comment_Author'],
                  row['Comment_Published'])

        try:
            cursor.execute(insert_query, values)
            mydb.commit()
        except Exception as e:
            print(f"Error inserting row: {e}")

    cursor.close()
    mydb.close()




def tables():

    news= channels_table()
    if news:
        st.write(news)
    else:
        playlist_table()
        videos_table()
        comments_table()

    return "Tables Created Successfully"





def show_channels_table():
    channelist=[]
    db=client["newdata"]
    coll1=db["chanal"]
    for ch_data in coll1.find({},{"_id":0,"channel_information":1}):
        channelist.append(ch_data["channel_information"])
    df=st.dataframe(channelist)
    return df


def show_playlists_table():
    pl_list=[]
    db=client["newdata"]
    coll1=db["chanal"]
    for pl_data in coll1.find({},{"_id":0,"playlist_information":1}):
        for i in range(len(pl_data["playlist_information"])):
                    pl_list.append(pl_data["playlist_information"][i])
    df1=st.dataframe(pl_list)
    return df1
    


def show_videos_table():
    vl_list=[]
    db=client["newdata"]
    coll1=db["chanal"]
    for vl_data in coll1.find({},{"_id":0,"video_information":1}):
           
        for i in range(len(vl_data["video_information"])):
                    vl_list.append(vl_data["video_information"][i])
    df2=st.dataframe(vl_list)
    return df2
    

def show_comments_table():
        cl_list=[]
        db=client["newdata"]
        coll1=db["chanal"]
        for cl_data in coll1.find({},{"_id":0,"comment_information":1}):
                for i in range(len(cl_data["comment_information"])):
                                cl_list.append(cl_data["comment_information"][i])
        df3=st.dataframe(cl_list)

        return df3


with st.sidebar:
    st.title(":red[YOUTUBE DATA HARVESTING AND WAREHOUSING]")
    st.header("Skills Take Away")
    st.caption("Python Scripting")
    st.caption("Data Collection")
    st.caption("MongoDB")
    st.caption("API Integration")
    st.caption("Data Management using MongoDB and SQL")

# Streamlit Main Content
st.title("YouTube Data Harvesting")
channel_id = st.text_input("Enter the YouTube Channel ID")

if st.button("Collect and Store Data"):
    if channel_id:
        ch_ids = [ch_data["channel_information"]["Channel_Id"] for ch_data in client["newdata"]["chanal"].find({}, {"_id": 0, "channel_information": 1})]
        if channel_id in ch_ids:
            st.success("Channel details for the given ID already exist.")
        else:
            result = channel_details(channel_id)
            st.success(result)
    else:
        st.error("Please enter a valid channel ID.")

all_channels= []
coll1=db["channel_details"]
for ch_data in coll1.find({},{"_id":0,"channel_information":1}):
    all_channels.append(ch_data["channel_information"]["Channel_Name"])

unique_channel= st.selectbox("Select the Channel",all_channels)


if st.button("Migrate to SQL"):
    result = tables()  # Assuming this function handles the migration
    st.success(result)

# Display Data from SQL Tables
st.subheader("View Data")
show_table = st.radio("Select the Table to View", ["CHANNELS", "PLAYLISTS", "VIDEOS", "COMMENTS"])

def execute_query(query):
    with psycopg2.connect(host="localhost", user="postgres", password="Alfred@123#", database="you", port="5432") as mydb:
        with mydb.cursor() as cursor:
            cursor.execute(query)
            result = cursor.fetchall()
    return result

def display_table(query, columns):
    data = execute_query(query)
    df = pd.DataFrame(data, columns=columns)
    st.write(df)

if show_table == "CHANNELS":
    display_table('''SELECT * FROM channels''', ["Channel Name", "Channel ID", "Subscribers", "Views", "Total Videos", "Channel Description", "Playlist ID"])

elif show_table == "PLAYLISTS":
    display_table('''SELECT * FROM playlists''', ["Playlist ID", "Title", "Channel ID", "Channel Name", "Published At", "Video Count"])

elif show_table == "VIDEOS":
    display_table('''SELECT * FROM videos''', ["Channel Name", "Channel ID", "Video ID", "Title", "Tags", "Thumbnail", "Description", "Published Date", "Duration", "Views", "Likes", "Comments", "Favorite Count", "Definition", "Caption Status"])

elif show_table == "COMMENTS":
    display_table('''SELECT * FROM comments''', ["Comment ID", "Video ID", "Comment Text", "Comment Author", "Comment Published"])

# SQL Queries
st.subheader("Run SQL Queries")
question = st.selectbox("Select your query", [
    "1. All the videos and the channel name",
    "2. Channels with most number of videos",
    "3. 10 most viewed videos",
    "4. Comments in each video",
    "5. Videos with highest likes",
    "6. Likes of all videos",
    "7. Views of each channel",
    "8. Videos published in the year 2022",
    "9. Average duration of all videos in each channel",
    "10. Videos with highest number of comments"
])

query_mapping = {
    "1. All the videos and the channel name": '''SELECT title AS videos, channel_name AS channelname FROM videos''',
    "2. Channels with most number of videos": '''SELECT channel_name AS channelname, total_videos AS no_videos FROM channels ORDER BY total_videos DESC''',
    "3. 10 most viewed videos": '''SELECT views AS views, channel_name AS channelname, title AS videotitle FROM videos WHERE views IS NOT NULL ORDER BY views DESC LIMIT 10''',
    "4. Comments in each video": '''SELECT comments AS no_comments, title AS videotitle FROM videos WHERE comments IS NOT NULL''',
    "5. Videos with highest likes": '''SELECT title AS videotitle, channel_name AS channelname, likes AS likecount FROM videos WHERE likes IS NOT NULL ORDER BY likes DESC''',
    "6. Likes of all videos": '''SELECT likes AS likecount, title AS videotitle FROM videos''',
    "7. Views of each channel": '''SELECT channel_name AS channelname, views AS totalviews FROM channels''',
    "8. Videos published in the year 2022": '''SELECT title AS video_title, published_date AS videorelease, channel_name AS channelname FROM videos WHERE EXTRACT(YEAR FROM published_date) = 2022''',
    "9. Average duration of all videos in each channel": '''SELECT channel_name AS channelname, AVG(duration) AS averageduration FROM videos GROUP BY channel_name''',
    "10. Videos with highest number of comments": '''SELECT title AS videotitle, channel_name AS channelname, comments AS comments FROM videos WHERE comments IS NOT NULL ORDER BY comments DESC'''
}

if question in query_mapping:
    query = query_mapping[question]
    result = execute_query(query)
    columns = {
        "1. All the videos and the channel name": ["Video Title", "Channel Name"],
        "2. Channels with most number of videos": ["Channel Name", "No of Videos"],
        "3. 10 most viewed videos": ["Views", "Channel Name", "Video Title"],
        "4. Comments in each video": ["No of Comments", "Video Title"],
        "5. Videos with highest likes": ["Video Title", "Channel Name", "Like Count"],
        "6. Likes of all videos": ["Like Count", "Video Title"],
        "7. Views of each channel": ["Channel Name", "Total Views"],
        "8. Videos published in the year 2022": ["Video Title", "Published Date", "Channel Name"],
        "9. Average duration of all videos in each channel": ["Channel Name", "Average Duration"],
        "10. Videos with highest number of comments": ["Video Title", "Channel Name", "Comments"]
    }
    st.write(pd.DataFrame(result, columns=columns[question]))



