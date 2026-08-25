#!/usr/bin/env python
import rospy
from pedsim_msgs.msg import AgentStates
from people_msgs.msg import People, Person
from geometry_msgs.msg import Point

def callback(data):
    people_msg = People()
    people_msg.header = data.header
    
    for agent in data.agent_states:
        person = Person()
        person.name = str(agent.id)
        person.position = agent.pose.position
        person.velocity = agent.twist.linear
        # Il social_layer non calcola la direzione se non ha anche la velocity
        person.reliability = 1.0
        people_msg.people.append(person)
        
    pub.publish(people_msg)

if __name__ == '__main__':
    rospy.init_node('pedsim_to_people_bridge')
    pub = rospy.Publisher('/people', People, queue_size=10)
    rospy.Subscriber('/pedsim_simulator/simulated_agents', AgentStates, callback)
    rospy.spin()